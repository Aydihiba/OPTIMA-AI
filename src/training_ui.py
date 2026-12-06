import streamlit as st

from src.training_recommender import matching_courses

def training_cards(model):
    courses = matching_courses(model=model)
    if not courses:
        st.info("The catalogue has no training resources for this model.")
        return

    for course in courses:
        with st.container(border=True):
            st.markdown(f"**{course['course_name']}**")
            st.write(course["center_name"])
            st.caption(" · ".join(filter(None, [course.get("resource_type"), course["category"]])))
            if course.get("match_scope"):
                st.caption(course["match_scope"])
            st.link_button("View resource", course["official_url"])
