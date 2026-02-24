# PDF to OWL Ontology Builder

This project extracts text from a PDF, processes it with natural language processing (spaCy), and automatically builds an OWL ontology from the extracted concepts and relations. The ontology is then visualized as an interactive directed graph and can be downloaded as a standard OWL file.

Built with **Streamlit**, **spaCy**, **owlready2**, **Pyvis**, and **NetworkX**.

---

## Features

- 📄 Upload any PDF file
- 🔍 Extract and preview the text content
- 🧠 NLP analysis (part‑of‑speech tagging, dependency parsing) using spaCy
- 🏷️ Create OWL classes from nouns and adjectives (lemmatized)
- 🔗 Extract relations:
  - Subject–verb–object triples (e.g., `cat` – `eat` – `mouse`)
  - Adjective–noun relations (e.g., `car` – `hasProperty` – `red`)
- 🧩 Build a full OWL ontology with classes, object properties, and subclass restrictions
- 🌐 Visualize the ontology as an interactive, **directed graph** with Pyvis (arrows show direction)
- 📥 Download the ontology as a standard RDF/XML (`.owl`) file
- 📖 View the raw OWL source directly in the app

---

## Technologies

- **[Streamlit](https://streamlit.io/)** – interactive web interface
- **[spaCy](https://spacy.io/)** – linguistic analysis (lemmatization, dependency parsing) with `en_core_web_lg`
- **[pypdf](https://pypdf.readthedocs.io/)** – PDF text extraction
- **[owlready2](https://owlready2.readthedocs.io/)** – OWL ontology creation and manipulation
- **[NetworkX](https://networkx.org/)** – graph data structure
- **[Pyvis](https://pyvis.readthedocs.io/)** – interactive graph visualization

---

## Installation

### Local (Python environment)

1. Clone the repository (or copy the `app.py` file).
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   python -m spacy download en_core_web_lg
   ```
3. streamlit run app.py

### Docker (inside [ml-environment](https://github.com/neF1anders/ML-environment))

This app can be launched from your host into the ml-workspace Docker container (part of a larger project).
Ensure the container is running and has the necessary dependencies installed (see above).

From the host terminal (Linux/macOS):
```bash
run.sh
```

Make sure the container’s port 8501 is published to the host (e.g., -p 8501:8501 when starting the container) so you can access the app at http://localhost:8501.
Usage

    Upload a PDF using the file uploader.

    Wait for the text extraction and NLP processing.

    The app displays a preview of the extracted text.

    An ontology is built from the linguistic analysis.

    You will see:

        An interactive graph of the ontology (nodes are concepts, edges are relations). Drag, zoom, and click to explore.

        A download button to save the ontology as ontology.owl.

        An expandable section showing the raw OWL (RDF/XML) code.

    Use the downloaded .owl file in any ontology editor (e.g., Protégé) or for further processing.


Axioms (restrictions):

    For each subject–verb–object triple, the subject class is made a subclass of
    ∃ verb.object (e.g., Car ⊑ ∃ drive.Road).

    For each adjective–noun pair, the noun class is made a subclass of
    ∃ hasProperty.Adjective (e.g., Car ⊑ ∃ hasProperty.Red).

    For each noun‑compound pair (modifier + head), the head noun is made a subclass of
    ∃ hasModifier.modifier (e.g., Learning ⊑ ∃ hasModifier.Machine).

This yields a lightweight ontology that captures the main concepts and their relationships from the document.
