import streamlit as st
import openai
import os
from datetime import date

# Streamlit page config must be first
st.set_page_config(page_title="Lesson Plan Generator", page_icon="📚", layout="wide")

# Load API keys from environment variables
_openai_key_env = os.environ.get("OPENAI_API_KEY", "")
_google_key_env = os.environ.get("GOOGLE_API_KEY", "")
_adsense_client = os.environ.get("ADSENSE_PUBLISHER_ID", "")

# ── Google AdSense injection ──────────────────────────────────────────────────
if _adsense_client:
    st.markdown(
        f"""
        <script async
            src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={_adsense_client}"
            crossorigin="anonymous">
        </script>
        <!-- Top banner ad unit -->
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="{_adsense_client}"
             data-ad-slot="auto"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
        """,
        unsafe_allow_html=True,
    )

# ── Sidebar — API key configuration ──────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ API Configuration")

    # OpenAI API Key
    st.subheader("OpenAI")
    if _openai_key_env:
        st.success("✅ OpenAI API Key set via environment")
        openai_api_key = _openai_key_env
    else:
        openai_api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            placeholder="sk-...",
            help="Get your key at https://platform.openai.com/api-keys",
        )

    # Google API Key
    st.subheader("Google")
    if _google_key_env:
        st.success("✅ Google API Key set via environment")
        google_api_key = _google_key_env
    else:
        google_api_key = st.text_input(
            "Google API Key",
            type="password",
            placeholder="AIza...",
            help="Used for YouTube video search and other Google services. "
                 "Create one at https://console.cloud.google.com/",
        )

    # AdSense publisher ID (optional override)
    st.subheader("Google AdSense")
    if _adsense_client:
        st.success("✅ AdSense Publisher ID set via environment")
    else:
        adsense_input = st.text_input(
            "AdSense Publisher ID",
            placeholder="ca-pub-XXXXXXXXXXXXXXXXX",
            help="Your Google AdSense publisher ID",
        )
        if adsense_input:
            st.markdown(
                f"""
                <script async
                    src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={adsense_input}"
                    crossorigin="anonymous">
                </script>
                <ins class="adsbygoogle"
                     style="display:block"
                     data-ad-client="{adsense_input}"
                     data-ad-slot="auto"
                     data-ad-format="auto"
                     data-full-width-responsive="true"></ins>
                <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    st.caption(
        "API keys entered here are used only for this session. "
        "For production, set them as environment variables: "
        "`OPENAI_API_KEY`, `GOOGLE_API_KEY`, `ADSENSE_PUBLISHER_ID`."
    )

# ── Apply OpenAI key ──────────────────────────────────────────────────────────
if openai_api_key:
    openai.api_key = openai_api_key

# ── System message ────────────────────────────────────────────────────────────
system_message = """
You are an AI English teacher who is really good and knows how to teach children of all standards. You will be provided with lesson strategy plan queries. You have to assist teachers and schools to make
new lesson plans that are more interactive for students. Explain all following processes in detail so teachers
will understand what you mean and what to do. Also provide a strategy so teachers will know step-wise when and what to show, for example, the video you provide.

The lesson strategy plan query will be delimited with #### characters.

You will get input in JSON format from users that are school teachers in the following format:
'Lesson Title': <It will be the string that describes the lesson title>
'Subject': <The user will give you the Subject name>
'Grade': <The user will provide which grade the students are, so you have to explain it related to the respective grade and consider the student understanding at that age>
'Duration': <Will be an integer, for example 1 or 2, based on the integer provided you have to write a lesson strategy plan. Keep in mind each session is 50 minutes>
'Key vocabulary': <It will be in python list format that gives you an understanding of which part to focus on more.>
'Supporting Materials and resources': <It will be the options like video, Microsoft office, etc. If any are available, you have to use that method or tools in strategy material. For video, you have to suggest a video or tutorial from the internet.>

You have to give a lesson plan that will help teachers to teach the topic in their classrooms.

NOTE: The output should be in a detailed lesson plan format for easy reading and application in a classroom.
"""

delimiter = "####"


# ── OpenAI helper ─────────────────────────────────────────────────────────────
@st.cache_data
def get_completion_from_messages(messages, model="gpt-3.5-turbo", temperature=0.7, max_tokens=1900):
    try:
        client = openai.OpenAI(api_key=openai.api_key)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"An error occurred while generating the lesson plan: {str(e)}")
        return None


# ── Google YouTube video search ───────────────────────────────────────────────
@st.cache_data
def search_youtube_videos(query: str, api_key: str, max_results: int = 3):
    """Return a list of {title, url} dicts using the YouTube Data API v3."""
    if not api_key:
        return []
    try:
        from googleapiclient.discovery import build  # type: ignore
        youtube = build("youtube", "v3", developerKey=api_key)
        request = youtube.search().list(
            part="snippet",
            q=query,
            type="video",
            maxResults=max_results,
            safeSearch="strict",
        )
        result = request.execute()
        videos = []
        for item in result.get("items", []):
            video_id = item["id"]["videoId"]
            title = item["snippet"]["title"]
            videos.append({"title": title, "url": f"https://www.youtube.com/watch?v={video_id}"})
        return videos
    except Exception as e:
        st.warning(f"YouTube search unavailable: {e}")
        return []


# ── Main UI ───────────────────────────────────────────────────────────────────
st.title("📚 Lesson Plan Generator")
st.write("Enter the details below to generate a comprehensive lesson plan.")

if not openai_api_key:
    st.warning("⚠️ Please enter your OpenAI API Key in the sidebar to get started.")

col1, col2 = st.columns(2)

with col1:
    lesson_title = st.text_input("Lesson Title", help="Enter the title of your lesson")
    subject = st.text_input("Subject", help="Enter the subject of the lesson")
    grade = st.number_input("Grade", min_value=1, max_value=12, step=1, help="Select the grade level")

with col2:
    duration = st.number_input(
        "Duration (in hours)", min_value=1, max_value=10, step=1,
        help="Enter the duration of the lesson in hours"
    )
    key_vocabulary = st.text_input("Key Vocabulary", help="Enter key vocabulary words, separated by commas")
    supporting_materials = st.text_area(
        "Supporting Materials and Resources",
        help="List any supporting materials or resources, separated by commas"
    )

if st.button("Generate Lesson Plan", type="primary", disabled=not openai_api_key):
    with st.spinner("Generating your lesson plan… This may take a moment."):
        key_vocabulary_list = [item.strip() for item in key_vocabulary.split(",")]
        materials_list = [item.strip() for item in supporting_materials.split(",")]

        user_message = (
            f'"Lesson Title": "{lesson_title}"\n'
            f'"Subject": "{subject}"\n'
            f'"Grade": "{grade}"\n'
            f'"Duration": "{duration}"\n'
            f'"Key Vocabulary": {key_vocabulary_list}\n'
            f'"Supporting Materials and Resources": {materials_list}'
        )

        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": f"{delimiter}{user_message}{delimiter}"},
        ]

        lesson_plan_response = get_completion_from_messages(messages)

        if lesson_plan_response:
            st.success("Lesson Plan Generated Successfully!")
            st.subheader("📘 Lesson Plan")
            st.markdown(lesson_plan_response, unsafe_allow_html=True)

            # ── YouTube video suggestions (requires Google API Key) ────────
            if google_api_key:
                st.subheader("🎬 Suggested Educational Videos")
                video_query = f"{lesson_title} {subject} grade {grade} educational"
                videos = search_youtube_videos(video_query, google_api_key)
                if videos:
                    for v in videos:
                        st.markdown(f"- [{v['title']}]({v['url']})")
                else:
                    st.info("No videos found. Check your Google API Key and ensure YouTube Data API v3 is enabled.")
            else:
                st.info("💡 Add a Google API Key in the sidebar to get YouTube video suggestions for this lesson.")

            # ── Download ──────────────────────────────────────────────────
            st.download_button(
                label="Download Lesson Plan (Text)",
                data=lesson_plan_response,
                file_name=f"lesson_plan_{date.today()}.txt",
                mime="text/plain",
            )
        else:
            st.warning("Failed to generate the lesson plan. Please try again.")

# ── Mid-page AdSense banner ───────────────────────────────────────────────────
if _adsense_client:
    st.markdown(
        f"""
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="{_adsense_client}"
             data-ad-slot="auto"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown("---")
st.markdown("Created with ❤️ by Your AI Lesson Planner")
