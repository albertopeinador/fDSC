import streamlit as st
# st.write('Working on it!')
with st.container(horizontal=True, horizontal_alignment='center', vertical_alignment='center'):
    with st.spinner('🔥 Warming UP! 🔥'):
        import annealings

st.set_page_config(page_title = "🥄", page_icon="./static/icons/Tab.ico", layout = "wide")


annealings.annealings()