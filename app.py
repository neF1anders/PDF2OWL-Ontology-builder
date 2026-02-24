import streamlit as st
import pypdf
import spacy
from owlready2 import *
import networkx as nx
from pyvis.network import Network
import tempfile
import os
import types



st.title("PDF → OWL Ontology (with owlready2)")

uploaded_file = st.file_uploader("Upload a PDF", type="pdf")
doc = None

def file_to_text(uploaded_file):
    global st, doc
    # Load spaCy model
    try:
        nlp = spacy.load("en_core_web_lg")
    except OSError:
        st.error("spaCy model not found. Please run: python -m spacy download en_core_web_lg")
        st.stop()

    if uploaded_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = tmp.name

        reader = pypdf.PdfReader(tmp_path)
        text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
        os.unlink(tmp_path)

        if not text.strip():
            st.warning("No text found in the PDF.")
            st.stop()

        st.subheader("Extracted Text Preview")
        st.text(text[:500] + ("..." if len(text) > 500 else ""))

        # Process with spaCy
        doc = nlp(text)

if uploaded_file is not None:
    file_to_text(uploaded_file)

    # ---------------------Collect triples----------------------
    noun_lemmas = set()
    adj_lemmas = set()
    for token in doc:
        if token.pos_ in ("NOUN", "PROPN"):
            noun_lemmas.add(token.lemma_.lower().strip())
        elif token.pos_ == "ADJ":
            adj_lemmas.add(token.lemma_.lower().strip())

    # Merge all lemmas into one set for class creation
    all_lemmas = noun_lemmas | adj_lemmas

    triples = []
    edge_checker = set()
    for token in doc:
        if token.dep_ in ("nsubj", "nsubjpass") and token.head.pos_ == "VERB":
            subj_lemma = token.lemma_.lower().strip()
            verb_lemma = token.head.lemma_
            # Find the object among the verb's children
            obj_lemma = None
            for child in token.head.children:
                if child.dep_ in ("dobj", "pobj", "attr") and child != token:
                    obj_lemma = child.lemma_.lower().strip()
                    break
            if subj_lemma in noun_lemmas and obj_lemma in noun_lemmas:
                triples.append((subj_lemma, verb_lemma, obj_lemma))
                edge_checker.update([subj_lemma, obj_lemma])

        if token.dep_ == "amod" and token.head.pos_ in ("NOUN", "PROPN"):
            adj_lemma = token.lemma_.lower().strip()
            noun_lemma = token.head.lemma_.lower().strip()
            if adj_lemma in adj_lemmas and noun_lemma in noun_lemmas:
                triples.append((noun_lemma, "PROPERTY", adj_lemma))
                edge_checker.update([noun_lemma, adj_lemma])

        if token.dep_ == "compound" and token.head.pos_ in ("NOUN", "PROPN"):
            modifier_lemma = token.lemma_.lower().strip()
            head_lemma = token.head.lemma_.lower().strip()
            if modifier_lemma in noun_lemmas and head_lemma in noun_lemmas:
                triples.append((head_lemma, "hasModifier", modifier_lemma))
                edge_checker.update([head_lemma, modifier_lemma])
        

    if not triples:
        st.warning("No noun chunks found – cannot build ontology.")
        st.stop()

    # --------------Create ontology with owlready2--------------
    onto = get_ontology("http://example.org/test.owl")
    skipped=0
    with onto:
        # Create classes
        classes = {}
        for lemma in all_lemmas:
            # Create class with safe name
            class_name = lemma.replace("-", "_").replace(".", "_")
            classes[lemma] = type(class_name, (Thing,), {})
        
        # Create object properties and add axioms
        for subj, verb, obj in triples:
            # Create property if it doesn't exist
            if verb not in onto.__dict__:
                prop = type(verb, (ObjectProperty,), {})
            else:
                prop = onto.__dict__[verb]
            try:
                classes[subj].is_a.append(prop.only(classes[obj]))
            except:
                skipped+=1
                pass
                
    st.success(f"Ontology built with {len(classes)} classes, {skipped} triplets skipped")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".owl") as tmp_owl:
        onto.save(file=tmp_owl.name, format="rdfxml")
        tmp_owl_path = tmp_owl.name

    # Provide download button
    with open(tmp_owl_path, "rb") as f:
        st.download_button(
            label="📥 Download OWL file",
            data=f,
            file_name="ontology.owl",
            mime="application/rdf+xml"
        )

    # ------------------Build graph and visualize--------------------
    G = nx.DiGraph()

    # Add nodes
    for lemma in all_lemmas:
        if lemma in edge_checker:
            G.add_node(lemma, label=lemma, shape="box")

    # Add edges
    for subj, verb, obj in triples:
        G.add_edge(subj, obj, label=verb)

    # Visualize
    net = Network(height="500px", width="100%", bgcolor="#ffffff", font_color="black")
    net.from_nx(G)
    for edge in net.edges:
        edge['arrows'] = 'to'

    with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp_html:
        net.save_graph(tmp_html.name)
        with open(tmp_html.name, 'r', encoding='utf-8') as f:
            html_data = f.read()
        os.unlink(tmp_html.name)

    st.subheader("Ontology Graph")
    st.components.v1.html(html_data, height=550)

    #--------------------------Ontology printing-------------------

    # Read content for display
    with open(tmp_owl_path, 'r', encoding='utf-8') as f:
        owl_content = f.read()

    # Show raw OWL in an expander
    with st.expander("Show raw OWL (RDF/XML)"):
        st.code(owl_content, language="xml")

    # Clean up
    os.unlink(tmp_owl_path)