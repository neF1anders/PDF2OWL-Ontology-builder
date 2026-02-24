import streamlit as st
import pypdf
import spacy
from owlready2 import *
import networkx as nx
from pyvis.network import Network
import tempfile
import os
import types

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_lg")
except OSError:
    st.error("spaCy model not found. Please run: python -m spacy download en_core_web_lg")
    st.stop()

st.title("PDF → OWL Ontology (with owlready2)")

uploaded_file = st.file_uploader("Upload a PDF", type="pdf")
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
    st.text(text[:1000] + ("..." if len(text) > 1000 else ""))

    # Process with spaCy
    doc = nlp(text)

    # Collect noun chunks
    chunk_texts = set()
    chunk_map = {}
    for chunk in doc.noun_chunks:
        norm = chunk.text.lower().strip().replace(" ", "_")
        if norm and len(norm) > 1:
            chunk_texts.add(norm)
            chunk_map[norm] = chunk.text

    # ---------------------Collect triples----------------------
    triples = []
    edge_checker = set()
    for token in doc:
        if token.dep_ in ("nsubj", "nsubjpass") and token.head.pos_ == "VERB":
            subj = token.text.lower().strip().replace(" ", "_")
            verb = token.head.lemma_
            obj = None
            for child in token.head.children:
                if child.dep_ in ("dobj", "pobj", "attr") and child != token:
                    obj = child.text.lower().strip().replace(" ", "_")
                    break
            if obj and subj in chunk_texts and obj in chunk_texts:
                triples.append((subj, verb, obj))
                edge_checker.add(subj)
                edge_checker.add(obj)

    if not chunk_texts:
        st.warning("No noun chunks found – cannot build ontology.")
        st.stop()

    # --------------Create ontology with owlready2--------------
    onto = get_ontology("http://example.org/test.owl")
    
    with onto:
        # Create classes
        classes = {}
        for chunk in chunk_texts:
            # Create class with safe name
            class_name = chunk.replace("-", "_").replace(".", "_")
            classes[chunk] = types.new_class(class_name, (Thing,))
        
        # Create object properties and add axioms
        for subj, verb, obj in triples:
            # Create property if it doesn't exist
            if verb not in onto.__dict__:
                prop = types.new_class(verb, (ObjectProperty,))
            else:
                prop = onto.__dict__[verb]
            
            # Add restriction: subj ⊑ ∃ prop.obj
            # In owlready2, we can use:
            classes[subj].is_a.append(prop.only(classes[obj]))

    st.success(f"Ontology built with {len(classes)} classes")

    # ------------------Build graph and visualize--------------------
    G = nx.DiGraph()
    
    # Add nodes
    for cls_name in classes:
        display_name = chunk_map.get(cls_name, cls_name)
        if cls_name in edge_checker:
            G.add_node(cls_name, label=display_name, shape="box")
    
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