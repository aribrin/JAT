import streamlit as st
import streamlit.components.v1
from langchain_community.chat_models import ChatOllama
from langchain.prompts import PromptTemplate
from docx import Document
import os

# --- Helper: Load .txt or .docx ---
def load_template(file) -> str:
    """Read uploaded file (txt or docx) and return text."""
    filename = file.name.lower()
    if filename.endswith(".txt"):
        return file.read().decode("utf-8")
    elif filename.endswith(".docx"):
        doc = Document(file)
        return "\n".join([para.text for para in doc.paragraphs])
    else:
        st.error("Please upload a .txt or .docx file.")
        return ""

# --- Initialize session state ---
if 'generated_letter' not in st.session_state:
    st.session_state.generated_letter = None
if 'filename' not in st.session_state:
    st.session_state.filename = None
if 'generation_count' not in st.session_state:
    st.session_state.generation_count = 0

# --- Streamlit UI ---
st.set_page_config(page_title="Cover Letter Generator", page_icon="✉️", layout="centered")
st.title("✉️ Cover Letter Generator (Local Ollama)")

uploaded_file = st.file_uploader("Upload your cover letter template (.txt or .docx):", type=["txt", "docx"])
job_description = st.text_area("Paste the job description here:", height=200)
company_name = st.text_input("Company name (used for output filename):")

generate_button = st.button("Generate Cover Letter")

if generate_button:
    if not uploaded_file or not job_description:
        st.warning("Please upload a template and paste a job description.")
    else:
        # --- Load template text ---
        template_text = load_template(uploaded_file)

        # --- Initialize LLM ---
        llm = ChatOllama(model="llama3", temperature=0.7)

        # --- Prompt ---
        prompt = PromptTemplate(
            input_variables=["cover_template", "job_description"],
            template=(
                "You are an experienced hiring manager helping someone write a sincere, human-sounding cover letter.\n\n"
                "Your goal is to make the letter sound like it was written by a thoughtful professional — natural, warm, and specific — "
                "not like an AI or template.\n\n"
                "Follow these guidelines strictly:\n\n"
                "CRITICAL RULES:\n"
                "- DO NOT copy exact phrases, percentages, or specific numbers from the job description (e.g., '80%', '1000 users', '$5M funding')\n"
                "- DO NOT use robotic or clichéd language (e.g., 'I am excited to apply', 'proven track record', 'hit the ground running')\n"
                "- DO NOT rewrite the entire cover letter - preserve the template structure and only fill in the blanks/placeholders\n"
                "- DO NOT include any meta-text like 'Here is your cover letter:' or similar introductions\n\n"
                "WHAT TO DO:\n"
                "- Fill in template blanks with relevant details from the job description, but paraphrase naturally\n"
                "- Use varied sentence structures - mix short and long sentences for natural rhythm\n"
                "- Write in a warm, professional tone as if speaking to a respected colleague\n"
                "- For YC companies with notation like 'CompanyName (S24)', use only 'CompanyName' in the output\n"
                "- Instead of copying metrics, express the general concept (e.g., 'rapid user growth' instead of '1000 users')\n"
                "- Connect your experience to the role's needs without directly quoting the job posting\n\n"
                "Template:\n{cover_template}\n\n"
                "Job Description:\n{job_description}\n\n"
                "Output only the final cover letter text - no preamble, no explanations, just the letter itself."
            ),
        )

        with st.spinner("Generating your custom cover letter..."):
            result = llm.invoke(prompt.format(cover_template=template_text, job_description=job_description))
            # Extract content from the response
            if hasattr(result, 'content'):
                result = result.content
            else:
                result = str(result)


        # --- Clean up unwanted prefixes ---
        unwanted_phrases = [
            "here is the rewritten cover letter:",
            "here is your rewritten cover letter:",
            "here is the cover letter:",
            "here is the cover letter:",
            "rewritten cover letter:",
            "final cover letter:",
        ]
        for phrase in unwanted_phrases:
            if result.lower().strip().startswith(phrase):
                result = result[len(phrase):].strip()

        # --- Additional heuristic cleanup ---
        if not result.strip().lower().startswith("dear"):
            idx = result.lower().find("dear ")
            if idx != -1:
                result = result[idx:].strip()

        # Use 'my' if company name is blank
        safe_name = company_name.strip().lower().replace(' ', '_') if company_name.strip() else 'my'
        filename = f"{safe_name}_cover_letter.txt"
        
        # Store in session state and increment counter to force UI refresh
        st.session_state.generated_letter = result
        st.session_state.filename = filename
        st.session_state.generation_count += 1

# --- Display output if available ---
if st.session_state.generated_letter:
    st.success("✅ Cover letter generated successfully!")

    col1, col2 = st.columns(2)
    
    with col1:
        st.download_button(
            label="📥 Download Cover Letter",
            data=st.session_state.generated_letter,
            file_name=st.session_state.filename,
            mime="text/plain",
            key="download_btn"
        )
    
    with col2:
        # JavaScript-based copy button that doesn't trigger rerun
        copy_button_html = f"""
        <button onclick="copyToClipboard()" style="
            background-color: #4CAF50;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        ">📋 Copy to Clipboard</button>
        <textarea id="textToCopy" style="position: absolute; left: -9999px;">{st.session_state.generated_letter}</textarea>
        <script>
        function copyToClipboard() {{
            var text = document.getElementById("textToCopy");
            text.select();
            text.setSelectionRange(0, 99999);
            navigator.clipboard.writeText(text.value).then(function() {{
                alert("Copied to clipboard!");
            }}, function(err) {{
                // Fallback for older browsers
                document.execCommand("copy");
                alert("Copied to clipboard!");
            }});
        }}
        </script>
        """
        st.components.v1.html(copy_button_html, height=50)

    st.text_area("📋 Your cover letter:", st.session_state.generated_letter, height=400, key=f"output_area_{st.session_state.generation_count}")
