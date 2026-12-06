import spacy
import re
from pypdf import PdfReader
import pandas as pd
import streamlit as st

# resumepath = input("Path to resume?(Leave blank for the sample resume)")
# if resumepath == "":
#    resumepath = "sampleresume.pdf"


@st.cache_resource
def load_nlp():
    return spacy.load("en_core_web_sm")


@st.cache_data
def loadSkills(csvpath):
    df = pd.read_csv(csvpath)
    return [s.lower() for s in df["Skill Name"].dropna().tolist()]


def extractText(path):
    reader = PdfReader(path)
    return "\n".join(p.extract_text() for p in reader.pages)


def extractEmail(emailtext):
    email_pattern = r"\b[a-za-z0-9._%+-]+@[a-za-z0-9.-]+\.[a-za-z]{2,}\b"
    match = re.search(email_pattern, emailtext)
    email = match.group() if match else None
    return email


def extractPhone(phonetext):
    phone_pattern = r"\+?[0-9]{1,4}[-.\s]?\(?[0-9]{1,3}\)?[-.\s]?[0-9]{2,4}[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,6}"
    match = re.search(phone_pattern, phonetext)
    phone = match.group() if match else None
    return phone


def extractName(nametext):
    doc = nlp(nametext)
    for entity in doc.ents:
        if entity.label_ == "PERSON":
            return entity.text

    # Fallback: take the first non-empty line
    lines = [l.strip() for l in nametext.split("\n") if l.strip()]
    if lines:
        return lines[0]

    return "No name found! (english)"


def extractSkills(text, skills_list):
    lowered = text.lower()
    found = []
    for skill in skills_list:
        if len(skill) <= 2 and skill.isalpha():
            # Short word-like skills ("go", "r", "v") match case-sensitively
            # so they don't fire on ordinary words like "go"
            variants = {skill.upper(), skill.capitalize()}
            pattern = (
                r"(?<![\w+#])(" + "|".join(map(re.escape, variants)) + r")(?![\w+#])"
            )
            if re.search(pattern, text):
                found.append(skill)
        else:
            pattern = r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])"
            if re.search(pattern, lowered):
                found.append(skill)
    return sorted(set(found))


def extractDegrees(text):
    degree_words = [
        "bsc",
        "b.s",
        "bs",
        "b.s.",
        "b.sc",
        "beng",
        "b.eng",
        "btech",
        "b.tech",
        "bachelor",
        "msc",
        "m.sc",
        "meng",
        "m.eng",
        "mtech",
        "m.tech",
        "master of",
        "master's",
        "masters",
        "mba",
        "phd",
        "ph.d",
        "hnd",
        "ond",
    ]
    university_words = ["university", "college", "polythecnic"]
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    results = []
    for i, line in enumerate(lines):
        if any(d in line.lower() for d in degree_words):
            uni = next(
                (
                    l
                    for l in lines[i : i + 3]
                    if any(u in l.lower() for u in university_words)
                ),
                None,
            )
            results.append([line, uni])
    return results

    # final_results = [
    # extractName(resume),
    # extractEmail(resume),
    # extractPhone(resume),
    # extractSkills(resume, loadSkills("technical_skills.csv")),
    # extractDegrees(resume),


# ]

# final = pd.DataFrame(columns=["name", "email", "phone", "skills", "degree"])
# final.loc[len(final)] = final_results
# print(final)
sampleresume = "sampleresume.pdf"
st.title("Resume analyzer")
st.caption("Upload a resume")

with st.sidebar:
    st.header("Inputs")
    uploaded = st.file_uploader("Upload resume in pdf", type="pdf")
    use_sample = st.checkbox("Use included sample resume? ", value=False)

source = uploaded if uploaded else (sampleresume if use_sample else None)

if source is None:
    st.info("Upload a spdf resume or check the sample box to get started!")
    st.stop()

nlp = load_nlp()
skills_list = loadSkills("technical_skills.csv")

with st.spinner("Analyzing resume..."):
    resume_text = extractText(source)
    profile = {
        "name": extractName(resume_text),
        "email": extractEmail(resume_text),
        "Phone": extractPhone(resume_text),
        "degrees": extractDegrees(resume_text),
        "skills": extractSkills(resume_text, skills_list),
    }
profile_tab, skills_tab, raw_tab = st.tabs(["Profile", "Skills", "Raw Text"])

with profile_tab:
    col1, col2, col3 = st.columns(3)
    col1.metric("Name: ", profile["name"])
    col2.metric("Email: ", profile["email"])
    col3.metric("Phone Number: ", profile["Phone"])
    st.subheader("Education")
    st.dataframe(
        pd.DataFrame(profile["degrees"], columns=["Degree", "Institution"]),
        use_container_width=True,
        hide_index=True,
    )
with skills_tab:
    st.metric("Skills detected", len(profile["skills"]))
    if profile["skills"]:
        st.markdown(" ".join(f"`{s}`" for s in profile["skills"]))
    else:
        st.write("No skills from your list were found.")

with raw_tab:
    st.text_area("Extracted text", resume_text, height=400)
