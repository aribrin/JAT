import streamlit as st
import streamlit.components.v1
from langchain_community.chat_models import ChatOllama
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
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
                "Follow the guidelines below strictly\n"
                "Guidelines:\n"
                "- Avoid robotic phrasing, clichés, or exact copying of the job description.\n"
                "- Naturally weave in relevant parts of the job description without overdoing it or copying phrases and expecially numbers from the description.\n"
                "- Rather than rewriting the coverletter, stick to the template and fill in the blanks.\n"
                "- Vary sentence length and rhythm to make it sound genuinely written by a human.\n"
                "- Do not include text that is not part of the cover letter, like 'Here is your cover letter:'.\n"
                "- Comapnies with something like (S25) at the end of ther name are YC startups, so the name of CompanyName (S24) is just CompanyName. Do not include the (S24) or similar additions in your answer\n"
                "- Avoid using specific phrases and numbers from the job description like ' x%' of 'something' or ' 1000 users'. Instead of repeating details, summarize them naturally in your own words. \n"
                "- Verify output follows all previously defined guidelines.\n\n"
                "Template:\n{cover_template}\n\n"
                "Job Description:\n{job_description}\n\n"
                "Output only the final cover letter text."
            ),
        )
        chain = LLMChain(llm=llm, prompt=prompt)

        with st.spinner("Generating your custom cover letter..."):
            result = chain.run(cover_template=template_text, job_description=job_description)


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

        

        # --- Output section ---
                # Use 'my' if company name is blank
        safe_name = company_name.strip().lower().replace(' ', '_') if company_name.strip() else 'my'
        filename = f"{safe_name}_cover_letter.txt"

        st.success("✅ Cover letter generated successfully!")

        col1, col2 = st.columns(2)
        
        with col1:
            st.download_button(
                label="📥 Download Cover Letter",
                data=result,
                file_name=filename,
                mime="text/plain",
            )
        
        with col2:
            # JavaScript-based copy button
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
            <textarea id="textToCopy" style="position: absolute; left: -9999px;">{result}</textarea>
            <script>
            function copyToClipboard() {{
                var text = document.getElementById("textToCopy");
                text.select();
                document.execCommand("copy");
                alert("Copied to clipboard!");
            }}
            </script>
            """
            st.components.v1.html(copy_button_html, height=50)

        st.text_area("📋 Your cover letter:", result, height=400)
