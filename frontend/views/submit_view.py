"""
Achievement Submission page.
Upload a certificate (or type its text) -> OCR -> information extraction ->
ML classification (+ SHAP-style explanation) -> duplicate detection -> submit.
"""

import pandas as pd
import streamlit as st

from ai_engine.ocr_engine import process_document
from ai_engine.nlp_extractor import extract_structured_information
from ai_engine.classifier import predict_achievement_category, CATEGORIES
from ai_engine.explainer import explain_prediction
from ai_engine.semantic_matcher import detect_duplicates
from backend.database import get_achievements, add_achievement
from frontend.session import current_user


def analyze(text, file_path="", image=None):
    user = current_user()
    info = extract_structured_information(text)
    result = {
        "text": text,
        "file_path": file_path,
        "image": image,
        "info": info,
        "ml": predict_achievement_category(text),
        "explain": explain_prediction(text),
        "duplicate": detect_duplicates(text, info["achievement_title"], get_achievements(),
                                       candidate_cert_id=info["certificate_id"], student_id=user["id"]),
    }
    st.session_state["analysis"] = result


def clean(value):
    return "" if not value or value.startswith("Not Detected") else value


def render():
    user = current_user()
    st.title("Submit Achievement")
    st.write("Upload your certificate. The system reads the text, finds the details and predicts the category.")

    file = st.file_uploader("Upload certificate (PDF, JPG or PNG)", type=["pdf", "png", "jpg", "jpeg"])
    typed = st.text_area("Certificate text (type it here if the file can't be read, or if you have no file)", height=100)

    if st.button("Analyze", type="primary"):
        text, path, image = typed, "", None
        if file is not None:
            doc = process_document(file.getvalue(), file.name)   # OCR step
            path, image = doc["file_path"], doc["preview_image"]
            if doc["raw_text"]:
                text = doc["raw_text"] + "\n" + typed
        if len(text.strip()) < 15:
            st.error("No text could be read from the file. Please type the certificate text in the box above.")
        else:
            analyze(text, path, image)

    result = st.session_state.get("analysis")
    if not result:
        return

    st.write("---")
    info, ml, dup = result["info"], result["ml"], result["duplicate"]

    if dup["is_duplicate"]:
        st.warning("Duplicate warning: " + dup["warning"])

    left, right = st.columns(2)

    with left:
        if result["image"] is not None:
            st.image(result["image"], caption="Uploaded certificate")
        st.subheader("Extracted text")
        st.write(result["text"])

        st.subheader("Predicted category")
        st.write(f"**{ml['predicted_category']}** (confidence {ml['confidence_percentage']}%)")
        if ml["low_confidence"]:
            st.info("The model is not sure. Please check the category.")

        st.subheader("Why this category? (important words)")
        words = result["explain"]["top_contributions"]
        if words:
            df = pd.DataFrame(words)[["token", "impact"]].set_index("token")
            st.bar_chart(df, horizontal=True)

    with right:
        st.subheader("Check details and submit")
        with st.form("submit_form"):
            title = st.text_input("Title", clean(info["achievement_title"]))
            predicted = ml["predicted_category"]
            category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(predicted))
            org = st.text_input("Organization", clean(info["organization"]))
            date = st.text_input("Date", clean(info["issue_date"]))
            position = st.text_input("Position", clean(info["position"]))
            cert_id = st.text_input("Certificate ID", clean(info["certificate_id"]) or "N/A")
            submitted = st.form_submit_button("Submit for verification", type="primary")

        if submitted:
            if not title.strip():
                st.error("Please enter a title.")
            else:
                add_achievement({
                    "student_id": user["id"], "student_name": user["full_name"], "title": title,
                    "category": category, "predicted_category": predicted, "confidence": ml["confidence"],
                    "organization": org, "issue_date": date, "position": position, "certificate_id": cert_id,
                    "file_path": result["file_path"], "extracted_text": result["text"],
                    "duplicate_warning": dup["warning"] if dup["is_duplicate"] else None,
                })
                del st.session_state["analysis"]
                st.success("Submitted! Faculty will verify it. You can see it in My Profile.")
