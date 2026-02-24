import streamlit as st
import pypdf
import spacy
from owlapy import iri
from owlready2 import OWLOntologyManager_Owlready2
from owlapy.owl_property import OWLObjectProperty 
from owlapy.class_expression import OWLClass
from owlapy.rdf import RDF
import networkx as nx
from pyvis.network import Network
import tempfile
import os
from collections import defaultdict

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    st.error("spaCy model not found. Please run: python -m spacy download en_core_web_sm")
    st.stop()

st.title("PDF → OWL Ontology (with OWLAPY)")

uploaded_file = st.file_uploader("Upload a PDF", type="pdf")
if uploaded_file is not None:
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    # Extract text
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

    # Collect noun chunks (as candidate classes)
    chunk_texts = set()
    chunk_map = {}  # Store original display text
    for chunk in doc.noun_chunks:
        # Store both normalized and original versions
        norm = chunk.text.lower().strip().replace(" ", "_")
        if norm and len(norm) > 1:
            chunk_texts.add(norm)
            chunk_map[norm] = chunk.text

    # Collect subject-verb-object triples
    triples = []  # (subject_norm, verb_lemma, object_norm)
    for token in doc:
        if token.dep_ in ("nsubj", "nsubjpass") and token.head.pos_ == "VERB":
            subj = token.text.lower().strip().replace(" ", "_")
            verb = token.head.lemma_
            # Find object
            obj = None
            for child in token.head.children:
                if child.dep_ in ("dobj", "pobj", "attr") and child != token:
                    obj = child.text.lower().strip().replace(" ", "_")
                    break
            if obj and subj in chunk_texts and obj in chunk_texts:
                triples.append((subj, verb, obj))

    if not chunk_texts:
        st.warning("No noun chunks found – cannot build ontology.")
        st.stop()

    # -------------------- Build OWL ontology with OWLAPY --------------------
    manager = OWLOntologyManager_Owlready2()
    onto = manager.create_ontology(iri.create("http://example.org/test.owl"))

    # Create classes for each noun chunk
    classes = {}
    for chunk in chunk_texts:
        class_iri = iri.create(f"http://example.org/test.owl#{chunk}")
        cls = OWLClass(class_iri, onto)
        classes[chunk] = cls

    # Create object properties for verbs and add subclass axioms
    properties = {}
    for subj, verb, obj in triples:
        # Get or create object property
        prop_iri = iri.create(f"http://example.org/test.owl#{verb}")
        if verb not in properties:
            prop = OWLObjectProperty(prop_iri, onto)
            properties[verb] = prop
        else:
            prop = properties[verb]

                # Add axiom: subj ⊑ ∃ prop.obj
        # Create a restriction (∃ prop.obj)
        restriction = OWLObjectSomeValuesFrom(prop, classes[obj])
        
        # Add the subclass axiom
        axiom = OWLSubClassOfAxiom(classes[subj], restriction)
        onto.add_axiom(axiom)

    st.success(f"Ontology built with {len(classes)} classes and {len(properties)} properties.")

    # -------------------- Build graph for visualization --------------------
    G = nx.DiGraph()

    # Add class nodes
    for cls_name in classes:
        display_name = chunk_map.get(cls_name, cls_name)
        G.add_node(cls_name, label=display_name, title=display_name, shape="box")

    # Add edges from triples
    for subj, verb, obj in triples:
        G.add_edge(subj, obj, label=verb)

    if G.number_of_nodes() == 0:
        st.warning("No graph could be built.")
        st.stop()

    # Visualize with pyvis
    net = Network(height="500px", width="100%", bgcolor="#ffffff", font_color="black")
    net.from_nx(G)
    net.set_options("""
    var options = {
      edges: {
        arrows: { to: { enabled: true } },
        color: { inherit: 'both' },
        smooth: false,
        font: { align: 'middle' }
      },
      physics: { enabled: true },
      nodes: { shape: 'box' }
    }
    """)

    # Save HTML to a temporary file and read it
    with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp_html:
        net.save_graph(tmp_html.name)
        with open(tmp_html.name, 'r', encoding='utf-8') as f:
            html_data = f.read()
        os.unlink(tmp_html.name)

    st.subheader("Ontology Graph (Classes and Object Properties)")
    st.components.v1.html(html_data, height=550)

    # Optionally show OWL serialization
    if st.checkbox("Show OWL (RDF/XML)"):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".owl") as tmp_owl:
            onto.save(tmp_owl.name, format="rdfxml")
            with open(tmp_owl.name, 'r') as f:
                owl_data = f.read()
            os.unlink(tmp_owl.name)
        st.code(owl_data[:2000] + ("..." if len(owl_data) > 2000 else ""), language="xml")