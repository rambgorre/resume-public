import streamlit as st
import os
import PyPDF2
from dotenv import load_dotenv
import google.generativeai as genai
import docx
from docx.shared import Pt, RGBColor
import re
from io import BytesIO

# Load environment variables from .env file
load_dotenv()

# Configure Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

def extract_text_from_pdf(pdf_file):
    """Extracts text from an uploaded PDF file."""
    reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text()
    return text

def extract_text_from_docx(docx_file):
    """Extracts text from an uploaded DOCX file."""
    doc = docx.Document(docx_file)
    text = "\n".join([para.text for para in doc.paragraphs])
    return text

def add_formatted_text(paragraph, text):
    """Parses **bold** markdown and adds formatted runs to a paragraph."""
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)

def create_docx(text):
    """Creates a professionally formatted DOCX file in memory from markdown text."""
    doc = docx.Document()
    
    # Customize Normal Style
    normal_style = doc.styles['Normal']
    normal_font = normal_style.font
    normal_font.name = 'Calibri'
    normal_font.size = Pt(11)
    
    # Customize Headings
    for h in ['Heading 1', 'Heading 2', 'Heading 3']:
        style = doc.styles[h]
        font = style.font
        font.name = 'Calibri'
        
    # Apply professional colors (e.g., dark navy blue for top headings)
    doc.styles['Heading 1'].font.color.rgb = RGBColor(31, 73, 125)
    doc.styles['Heading 2'].font.color.rgb = RGBColor(54, 95, 145)
    doc.styles['Heading 3'].font.color.rgb = RGBColor(0, 0, 0)
    
    doc.styles['Heading 1'].font.size = Pt(16)
    doc.styles['Heading 1'].font.bold = True
    doc.styles['Heading 2'].font.size = Pt(14)
    doc.styles['Heading 2'].font.bold = True
    doc.styles['Heading 3'].font.size = Pt(12)
    doc.styles['Heading 3'].font.bold = True
    
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        if line.startswith('# '):
            p = doc.add_paragraph(style='Heading 1')
            add_formatted_text(p, line[2:])
        elif line.startswith('## '):
            p = doc.add_paragraph(style='Heading 2')
            add_formatted_text(p, line[3:])
        elif line.startswith('### '):
            p = doc.add_paragraph(style='Heading 3')
            add_formatted_text(p, line[4:])
        elif line.startswith('- ') or line.startswith('* '):
            p = doc.add_paragraph(style='List Bullet')
            add_formatted_text(p, line[2:])
        elif line == '---' or line.startswith('___'):
            p = doc.add_paragraph()
            p.add_run('_' * 60).bold = True
        else:
            p = doc.add_paragraph()
            add_formatted_text(p, line)
    
    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()

def process_resume(resume_text, jd_text, num_projects):
    """Calls Gemini 1.5 Flash to rewrite resume projects based on JD."""
    # Ensure API key is set
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY not found in .env file")
        
    model = genai.GenerativeModel('gemini-3-flash-preview')
    
    prompt = (
        f"You are an expert resume writer. Please update the provided resume to better match this Job Description: {jd_text}\n"
        f"Rules:\n"
        f"1. STRICTLY DO NOT REMOVE any existing data, experiences, bullet points, or history from the resume. Every original bullet point must be kept, but you should rephrase and rewrite them to sound more impactful and professional.\n"
        f"2. For the top {num_projects} projects, after rewriting the existing points, you MUST creatively add 2-3 new, strong bullet points derived directly from the Job Description that are tailored to fit seamlessly into the context of the project.\n"
        f"3. For the Technology Stack/Skills section: keep all existing technologies the candidate has worked on, categorize them better (e.g., Frontend, Backend, Cloud, Tools), and add relevant technologies from the Job Description.\n"
        f"4. Output the FULL updated resume in structured Markdown format. Use proper headings (#, ##), bullet points (-), and bold text (**) for emphasis."
    )
    
    # Passing the prompt and the resume text to the model
    response = model.generate_content([prompt, f"Resume Text:\n{resume_text}"])
    
    return response.text

# Streamlit UI Configuration
st.set_page_config(page_title="Resume Tailor AI", page_icon="📄", layout="wide")

st.title("Resume Tailor AI 🚀")
st.write("Upload your resume and a job description to tailor your project experiences using Gemini AI.")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("1. Upload Resume")
    uploaded_file = st.file_uploader("Upload your Resume (PDF or DOCX)", type=["pdf", "docx"])

    st.subheader("2. Project Configuration")
    num_projects = st.slider("Number of projects to update", min_value=1, max_value=5, value=2)

with col2:
    st.subheader("3. Job Description")
    jd_text = st.text_area("Paste the Job Description here", height=250)

if st.button("Tailor Resume", type="primary"):
    if uploaded_file is not None and jd_text.strip():
        with st.spinner("Extracting text and tailoring resume using Gemini 3 Flash Preview..."):
            try:
                # Extract text based on file type
                if uploaded_file.name.lower().endswith(".pdf"):
                    resume_text = extract_text_from_pdf(uploaded_file)
                elif uploaded_file.name.lower().endswith(".docx"):
                    resume_text = extract_text_from_docx(uploaded_file)
                else:
                    st.error("Unsupported file format.")
                    st.stop()
                
                # Process resume with Gemini
                updated_resume = process_resume(resume_text, jd_text, num_projects)
                
                st.success("Resume successfully tailored!")
                
                st.subheader("Tailored Resume Output")
                # Display the final result in a clear text box in Streamlit (using markdown/text area)
                st.markdown("### Preview:")
                st.markdown(updated_resume)
                
                # Provide a raw text view/copy option
                with st.expander("View Raw Text"):
                    st.text_area("Copy your tailored resume text below:", value=updated_resume, height=400)
                
                # Document Download Option
                st.divider()
                docx_bytes = create_docx(updated_resume)
                st.download_button(
                    label="📄 Download Tailored Resume (.docx)",
                    data=docx_bytes,
                    file_name="Tailored_Resume.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )
                
            except Exception as e:
                st.error(f"An error occurred: {e}")
    else:
        st.warning("Please upload a resume and paste a job description before proceeding.")
