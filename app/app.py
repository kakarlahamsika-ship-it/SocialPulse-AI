
import os
import json
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

from auth import show_auth_page, logout
from supabase_client import get_supabase_client


# =========================================================
# 1. CONFIGURATION
# =========================================================

load_dotenv()

st.set_page_config(
    page_title="SocialPulse AI",
    page_icon="◎",
    layout="wide",
    initial_sidebar_state="expanded"
)

APP_NAME = "SocialPulse AI"
MODEL_NAME = "openai/gpt-oss-120b"


def get_setting(name, default=None):
    """Read settings from environment variables or Streamlit secrets."""
    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# =========================================================
# 2. AUTHENTICATION
# =========================================================

if "auth_user" not in st.session_state:
    show_auth_page()
    st.stop()

current_user = st.session_state.auth_user
user_id = current_user["id"]
user_email = current_user.get("email", "User")

base_bank_id = get_setting(
    "HINDSIGHT_BANK_ID",
    "socialpulse-memory"
)

bank_id = f"{base_bank_id}-{user_id}"


# =========================================================
# 3. SESSION STATE
# =========================================================

pages = [
    "Dashboard",
    "Agent Workspace",
    "Campaign History",
    "Campaign Intelligence",
    "AI Content Studio",
    "Memory Explorer",
    "Execution Logs",
    "Integrations",
    "Settings"
]

defaults = {
    "page": "Dashboard",
    "campaign_count": 0,
    "campaign_history": [],
    "last_analysis": "",
    "last_campaign": {},
    "last_memory": "",
    "execution_logs": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Keep the navigation widget synchronized with the current page.
if "navigation" not in st.session_state:
    st.session_state.navigation = st.session_state.page


def navigate_to(page):
    """Synchronize sidebar navigation and current page."""
    if page in pages:
        st.session_state.navigation = page
        st.session_state.page = page


def sync_navigation():
    """Update current page when the sidebar radio selection changes."""
    st.session_state.page = st.session_state.navigation


def log_event(event, status="Success"):
    st.session_state.execution_logs.insert(
        0,
        {
            "time": datetime.now().strftime(
                "%d-%m-%Y %I:%M:%S %p"
            ),
            "event": event,
            "status": status
        }
    )


# =========================================================
# 4. APPLICATION STYLING
# =========================================================

st.markdown("""
<style>
    .stApp {
        background-color: #f6faf7;
        color: #24352b;
    }

    [data-testid="stSidebar"] {
        background-color: #eaf4ed;
        border-right: 1px solid #d8e7dc;
    }

    [data-testid="stSidebar"] * {
        color: #24352b;
    }

    .main-title {
        font-size: 34px;
        font-weight: 800;
        color: #214b35;
        margin-bottom: 4px;
    }

    .sub-title {
        color: #687d70;
        font-size: 15px;
        margin-bottom: 18px;
    }

    .hero {
        background: linear-gradient(120deg, #dcefe2, #edf7ef);
        padding: 28px;
        border-radius: 18px;
        border: 1px solid #cfe3d4;
        margin-bottom: 22px;
    }

    .hero h2 {
        color: #214b35;
        margin: 0 0 8px 0;
    }

    .hero p {
        color: #4d6857;
        margin: 0;
    }

    .metric-card {
        background: white;
        border: 1px solid #e0ebe3;
        border-radius: 14px;
        padding: 18px;
        min-height: 105px;
    }

    .metric-label {
        color: #718477;
        font-size: 13px;
    }

    .metric-value {
        color: #214b35;
        font-size: 28px;
        font-weight: 800;
        margin-top: 5px;
    }

    .info-card {
        background: white;
        border: 1px solid #e0ebe3;
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 12px;
    }

    .memory-card {
        background: #edf7ef;
        border-left: 4px solid #64a77a;
        border-radius: 9px;
        padding: 14px;
        margin: 8px 0;
    }

    div.stButton > button {
        background-color: #b9dfc4;
        color: #214b35;
        border: 1px solid #a6d2b3;
        border-radius: 9px;
        font-weight: 650;
    }

    div.stButton > button:hover {
        background-color: #a6d2b3;
        color: #173c28;
        border-color: #8fc5a0;
    }

    div[data-testid="stFormSubmitButton"] button {
        background-color: #b9dfc4;
        color: #214b35;
        border-radius: 9px;
        font-weight: 700;
    }

    div[data-testid="stFormSubmitButton"] button:hover {
        background-color: #a6d2b3;
        color: #173c28;
    }

    [data-testid="stMetric"] {
        background: white;
        border: 1px solid #e0ebe3;
        border-radius: 12px;
        padding: 14px;
    }

    .small-muted {
        color: #718477;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# 5. API CLIENTS
# =========================================================

def get_groq():
    api_key = get_setting("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing from your environment or Streamlit secrets."
        )

    return Groq(api_key=api_key)


def get_hindsight():
    api_key = get_setting("HINDSIGHT_API_KEY")

    base_url = get_setting(
        "HINDSIGHT_BASE_URL",
        "https://api.hindsight.ai"
    )

    if not api_key:
        raise ValueError(
            "HINDSIGHT_API_KEY is missing from your environment or Streamlit secrets."
        )

    client = Hindsight(
        base_url=base_url,
        api_key=api_key
    )

    client.create_bank(
        bank_id=bank_id,
        name=f"SocialPulse AI - {user_email}"
    )

    return client


def run_groq(system_prompt, user_prompt):
    client = get_groq()

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.5
    )

    return response.choices[0].message.content


def get_supabase():
    return get_supabase_client()


# =========================================================
# 6. CAMPAIGN DATABASE FUNCTIONS
# =========================================================

def save_campaign_to_database(campaign, analysis):
    supabase = get_supabase()

    record = {
        "user_id": user_id,
        "brand": campaign["brand"],
        "platform": campaign["platform"],
        "topic": campaign["topic"],
        "post_type": campaign["post_type"],
        "posting_time": campaign["posting_time"],
        "likes": campaign["likes"],
        "comments": campaign["comments"],
        "shares": campaign["shares"],
        "feedback": campaign["feedback"],
        "analysis": analysis
    }

    supabase.table("campaigns").insert(record).execute()


def load_campaign_history():
    supabase = get_supabase()

    response = (
        supabase.table("campaigns")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )

    return response.data or []


# =========================================================
# 7. GENERAL UI FUNCTIONS
# =========================================================

def page_header(title, subtitle):
    st.markdown(
        f'<div class="main-title">{title}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="sub-title">{subtitle}</div>',
        unsafe_allow_html=True
    )

    st.divider()


def metric_card(label, value):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_memory_results(results):
    if not results:
        st.info("No related memories were found.")
        return

    for item in results:
        memory_text = getattr(item, "text", str(item))

        st.markdown(
            f'<div class="memory-card">{memory_text}</div>',
            unsafe_allow_html=True
        )


def get_memory_text(client, query):
    result = client.recall(
        bank_id=bank_id,
        query=query
    )

    memories = []

    for item in result.results:
        memories.append(
            getattr(item, "text", str(item))
        )

    return "\n".join(memories), result.results


# =========================================================
# 8. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown(
        """
        <div style="padding:12px 4px 20px 4px;">
            <div style="font-size:27px;font-weight:800;color:#214b35;">
                ◎ SocialPulse AI
            </div>
            <div style="font-size:12px;color:#718477;">
                Memory-Powered Social Media Agent
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.radio(
        "NAVIGATION",
        pages,
        key="navigation",
        on_change=sync_navigation
    )

    st.divider()

    st.caption(f"Logged in: {user_email}")

    if st.button("Logout", use_container_width=True):
        logout()

    st.divider()

    st.caption("Powered by Groq + Hindsight + Supabase")


# =========================================================
# 9. DASHBOARD
# =========================================================

if st.session_state.page == "Dashboard":

    st.markdown(
        """
        <div class="hero">
            <h2>Welcome to SocialPulse AI</h2>
            <p>
                Your AI-powered social media campaign assistant.
                Analyze campaigns, learn from past results,
                and create better content using long-term memory.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    page_header(
        "Dashboard",
        "Your campaign workspace and AI agent overview."
    )

    total_campaigns = st.session_state.campaign_count

    try:
        saved_campaigns = load_campaign_history()
        total_campaigns = len(saved_campaigns)

    except Exception:
        saved_campaigns = st.session_state.campaign_history

    col1, col2, col3 = st.columns(3)

    with col1:
        metric_card(
            "Campaigns saved",
            total_campaigns
        )

    with col2:
        metric_card(
            "Campaigns this session",
            st.session_state.campaign_count
        )

    with col3:
        metric_card(
            "Agent events",
            len(st.session_state.execution_logs)
        )

    st.subheader("Your AI workspace")

    c1, c2 = st.columns(2)

    with c1:

        st.markdown(
            """
            <div class="info-card">
                <h4>Campaign Analysis Agent</h4>
                <p>
                    Analyze campaign performance and receive
                    AI recommendations.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.button(
            "Open Agent Workspace",
            use_container_width=True,
            key="open_agent_workspace",
            on_click=navigate_to,
            args=("Agent Workspace",)
        )

    with c2:

        st.markdown(
            """
            <div class="info-card">
                <h4>AI Content Studio</h4>
                <p>
                    Generate social media captions, hashtags,
                    and content ideas.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.button(
            "Open Content Studio",
            use_container_width=True,
            key="open_content_studio",
            on_click=navigate_to,
            args=("AI Content Studio",)
        )

    st.subheader("Recent campaign activity")

    if saved_campaigns:

        for campaign in saved_campaigns[:5]:

            st.markdown(
                f"""
                <div class="info-card">
                    <b>{campaign.get('brand', 'Campaign')}</b>
                    <p>{campaign.get('topic', '')}</p>
                    <span class="small-muted">
                        {campaign.get('platform', '')}
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

    else:
        st.info(
            "No campaigns saved yet. Start by analyzing your first campaign."
        )


# =========================================================
# 10. AGENT WORKSPACE
# =========================================================

elif st.session_state.page == "Agent Workspace":

    page_header(
        "Agent Workspace",
        "Enter campaign information and let your AI agent analyze it."
    )

    with st.form("campaign_form"):

        st.subheader("Campaign information")

        brand = st.text_input(
            "Brand or business name",
            placeholder="Example: KH Creatives"
        )

        platform = st.selectbox(
            "Social media platform",
            [
                "Instagram",
                "Facebook",
                "LinkedIn",
                "YouTube",
                "X",
                "Other"
            ]
        )

        topic = st.text_input(
            "Campaign topic",
            placeholder="Example: New product launch"
        )

        post_type = st.selectbox(
            "Content type",
            [
                "Image",
                "Video",
                "Reel",
                "Carousel",
                "Story",
                "Text"
            ]
        )

        posting_time = st.text_input(
            "Posting time",
            placeholder="Example: 7 PM"
        )

        st.subheader("Campaign performance")

        c1, c2, c3 = st.columns(3)

        with c1:
            likes = st.number_input(
                "Likes",
                min_value=0,
                step=1
            )

        with c2:
            comments = st.number_input(
                "Comments",
                min_value=0,
                step=1
            )

        with c3:
            shares = st.number_input(
                "Shares",
                min_value=0,
                step=1
            )

        feedback = st.text_area(
            "Additional observations or audience feedback",
            placeholder="Example: Customers liked the product design..."
        )

        submitted = st.form_submit_button(
            "Analyze Campaign",
            use_container_width=True
        )

    if submitted:

        if not brand.strip() or not topic.strip():

            st.error(
                "Please enter both brand name and campaign topic."
            )

        else:

            campaign = {
                "brand": brand.strip(),
                "platform": platform,
                "topic": topic.strip(),
                "post_type": post_type,
                "posting_time": posting_time,
                "likes": int(likes),
                "comments": int(comments),
                "shares": int(shares),
                "feedback": feedback.strip(),
                "created_at": datetime.now().isoformat()
            }

            hindsight_client = None

            try:

                with st.spinner(
                    "Your AI agent is recalling memories and analyzing the campaign..."
                ):

                    hindsight_client = get_hindsight()

                    memory_query = (
                        f"Previous campaigns, results, audience feedback, "
                        f"and recommendations for the brand {brand} "
                        f"on {platform}."
                    )

                    recalled_memory, memory_results = get_memory_text(
                        hindsight_client,
                        memory_query
                    )

                    if not recalled_memory:
                        recalled_memory = (
                            "No previous campaign memories found."
                        )

                    system_prompt = """
                    You are SocialPulse AI, an intelligent social media
                    campaign analysis agent.

                    Analyze the supplied campaign data carefully.
                    Do not invent missing metrics or claim access to live
                    social media accounts.

                    Give practical, clear recommendations.
                    """

                    user_prompt = f"""
                    Analyze this social media campaign.

                    CAMPAIGN DETAILS:
                    {json.dumps(campaign, indent=2)}

                    RELEVANT LONG-TERM MEMORY:
                    {recalled_memory}

                    Prepare the report with these sections:

                    1. Campaign Overview
                    2. Performance Observations
                    3. Audience Engagement Interpretation
                    4. What Appears to Be Working
                    5. Areas for Improvement
                    6. Three Actionable Recommendations
                    7. Improved Sample Caption
                    8. Suggested Content Format and Posting Strategy
                    9. How Previous Campaign Memory Influenced This Analysis

                    Important:
                    - Explain that the metrics were manually entered.
                    - Do not calculate engagement rate because reach and
                      impressions were not supplied.
                    - Clearly distinguish evidence from suggestions.
                    """

                    analysis = run_groq(
                        system_prompt,
                        user_prompt
                    )

                    memory_content = f"""
                    SocialPulse AI campaign record

                    Brand: {brand}
                    Platform: {platform}
                    Topic: {topic}
                    Content type: {post_type}
                    Posting time: {posting_time}
                    Likes: {likes}
                    Comments: {comments}
                    Shares: {shares}
                    Feedback: {feedback}

                    AI campaign analysis:
                    {analysis}
                    """

                    hindsight_client.retain(
                        bank_id=bank_id,
                        content=memory_content,
                        context="Social media campaign analysis"
                    )

                    st.session_state.last_campaign = campaign
                    st.session_state.last_analysis = analysis
                    st.session_state.last_memory = recalled_memory

                    st.session_state.campaign_count += 1

                    st.session_state.campaign_history.insert(
                        0,
                        {
                            **campaign,
                            "analysis": analysis
                        }
                    )

                    log_event(
                        f"Campaign analyzed: {brand}",
                        "Success"
                    )

                st.success("Campaign analysis completed!")

                try:

                    save_campaign_to_database(
                        campaign,
                        analysis
                    )

                    st.success(
                        "Campaign saved to your Supabase account."
                    )

                except Exception as database_error:

                    st.warning(
                        "Analysis completed, but campaign history could "
                        f"not be saved to Supabase: {database_error}"
                    )

                st.subheader("AI Campaign Analysis")
                st.markdown(analysis)

                st.subheader("Memories used by the agent")

                if memory_results:
                    show_memory_results(memory_results)

                else:
                    st.info(
                        "This was the first stored campaign for this brand."
                    )

            except Exception as error:

                log_event(
                    "Campaign analysis failed",
                    "Failed"
                )

                st.error(
                    f"Campaign analysis failed: {error}"
                )

            finally:

                if hindsight_client:

                    try:
                        hindsight_client.close()

                    except Exception:
                        pass


# =========================================================
# 11. CAMPAIGN HISTORY
# =========================================================

elif st.session_state.page == "Campaign History":

    page_header(
        "Campaign History",
        "Review campaigns saved to your account."
    )

    try:

        campaigns = load_campaign_history()

        if not campaigns:

            st.info(
                "You have no saved campaigns yet."
            )

        else:

            st.write(
                f"Total saved campaigns: **{len(campaigns)}**"
            )

            for index, campaign in enumerate(campaigns):

                title = (
                    f"{campaign.get('brand', 'Campaign')} — "
                    f"{campaign.get('topic', 'Untitled')}"
                )

                with st.expander(title):

                    st.write(
                        "**Platform:**",
                        campaign.get("platform")
                    )

                    st.write(
                        "**Content type:**",
                        campaign.get("post_type")
                    )

                    st.write(
                        "**Posting time:**",
                        campaign.get("posting_time")
                    )

                    st.write(
                        "**Likes:**",
                        campaign.get("likes")
                    )

                    st.write(
                        "**Comments:**",
                        campaign.get("comments")
                    )

                    st.write(
                        "**Shares:**",
                        campaign.get("shares")
                    )

                    st.write(
                        "**Feedback:**",
                        campaign.get("feedback")
                    )

                    st.markdown("**AI Analysis**")

                    st.markdown(
                        campaign.get("analysis")
                        or "No analysis available."
                    )

                    st.caption(
                        f"Created: {campaign.get('created_at', 'Not available')}"
                    )

    except Exception as error:

        st.error(
            f"Could not load campaign history: {error}"
        )

        st.info(
            "Check that the campaigns table exists and that your "
            "Supabase authentication and Row Level Security policies are configured."
        )


# =========================================================
# 12. CAMPAIGN INTELLIGENCE
# =========================================================

elif st.session_state.page == "Campaign Intelligence":

    page_header(
        "Campaign Intelligence",
        "Understand your latest campaign and its AI-generated insights."
    )

    campaign = st.session_state.last_campaign

    if not campaign:

        st.info(
            "Analyze a campaign first to see its intelligence report."
        )

    else:

        st.subheader(
            campaign.get("brand", "Campaign")
        )

        st.write(
            "**Topic:**",
            campaign.get("topic")
        )

        st.write(
            "**Platform:**",
            campaign.get("platform")
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Likes",
            campaign.get("likes", 0)
        )

        c2.metric(
            "Comments",
            campaign.get("comments", 0)
        )

        c3.metric(
            "Shares",
            campaign.get("shares", 0)
        )

        st.caption(
            "These are manually entered campaign metrics, not live "
            "social media API data. Reach and impressions are not collected."
        )

        st.subheader("AI Analysis")

        if st.session_state.last_analysis:
            st.markdown(
                st.session_state.last_analysis
            )


# =========================================================
# 13. AI CONTENT STUDIO
# =========================================================

elif st.session_state.page == "AI Content Studio":

    page_header(
        "AI Content Studio",
        "Generate social media content with Groq AI."
    )

    with st.form("content_form"):

        brand_name = st.text_input(
            "Brand name",
            placeholder="Example: SocialPulse AI"
        )

        content_platform = st.selectbox(
            "Platform",
            [
                "Instagram",
                "Facebook",
                "LinkedIn",
                "YouTube",
                "X"
            ]
        )

        content_topic = st.text_input(
            "What is your content about?",
            placeholder="Example: Launching a new product"
        )

        tone = st.selectbox(
            "Writing tone",
            [
                "Professional",
                "Friendly",
                "Creative",
                "Informative",
                "Funny",
                "Persuasive"
            ]
        )

        content_submit = st.form_submit_button(
            "Generate Content",
            use_container_width=True
        )

    if content_submit:

        if not brand_name.strip() or not content_topic.strip():

            st.error(
                "Please enter a brand name and content topic."
            )

        else:

            try:

                with st.spinner(
                    "Creating your social media content..."
                ):

                    system_prompt = """
                    You are a professional social media content creator.
                    Create original, platform-appropriate content.
                    Avoid unsupported claims.
                    """

                    user_prompt = f"""
                    Brand: {brand_name}
                    Platform: {content_platform}
                    Topic: {content_topic}
                    Tone: {tone}

                    Generate:
                    1. Three different captions.
                    2. Ten relevant hashtags.
                    3. Two creative content ideas.
                    4. One call-to-action.

                    Use clear formatting.
                    """

                    content_result = run_groq(
                        system_prompt,
                        user_prompt
                    )

                st.success(
                    "Content generated successfully!"
                )

                st.markdown(content_result)

                log_event(
                    f"Content generated for {brand_name}",
                    "Success"
                )

            except Exception as error:

                log_event(
                    "Content generation failed",
                    "Failed"
                )

                st.error(
                    f"Content generation failed: {error}"
                )


# =========================================================
# 14. MEMORY EXPLORER
# =========================================================

elif st.session_state.page == "Memory Explorer":

    page_header(
        "Memory Explorer",
        "Search the long-term campaign memories stored by your AI agent."
    )

    query = st.text_input(
        "Search your campaign memories",
        placeholder="Example: What worked well for my Instagram campaigns?"
    )

    if st.button(
        "Search Memories",
        use_container_width=True
    ):

        if not query.strip():

            st.warning(
                "Enter a question to search your memories."
            )

        else:

            hindsight_client = None

            try:

                with st.spinner(
                    "Searching Hindsight memory..."
                ):

                    hindsight_client = get_hindsight()

                    memory_text, memory_results = get_memory_text(
                        hindsight_client,
                        query
                    )

                st.session_state.last_memory = memory_text

                if memory_results:

                    st.success(
                        f"Found {len(memory_results)} relevant memory results."
                    )

                    show_memory_results(memory_results)

                else:

                    st.info(
                        "No relevant memories found."
                    )

                log_event(
                    "Memory search completed",
                    "Success"
                )

            except Exception as error:

                log_event(
                    "Memory search failed",
                    "Failed"
                )

                st.error(
                    f"Memory search failed: {error}"
                )

            finally:

                if hindsight_client:

                    try:
                        hindsight_client.close()

                    except Exception:
                        pass

    if st.session_state.last_memory:

        st.subheader("Last retrieved memory")

        st.write(
            st.session_state.last_memory
        )


# =========================================================
# 15. EXECUTION LOGS
# =========================================================

elif st.session_state.page == "Execution Logs":

    page_header(
        "Execution Logs",
        "Review the activity of your SocialPulse AI agent in this session."
    )

    if not st.session_state.execution_logs:

        st.info(
            "No agent events recorded yet."
        )

    else:

        for event in st.session_state.execution_logs:

            with st.container(border=True):

                st.write(
                    f"**{event['event']}**"
                )

                st.caption(
                    event["time"]
                )

                if event["status"] == "Success":

                    st.success(
                        event["status"]
                    )

                else:

                    st.error(
                        event["status"]
                    )


# =========================================================
# 16. INTEGRATIONS
# =========================================================

elif st.session_state.page == "Integrations":

    page_header(
        "Integrations",
        "Services connected to your SocialPulse AI application."
    )

    integrations = [
        (
            "Groq AI",
            "AI campaign analysis and content generation",
            bool(get_setting("GROQ_API_KEY"))
        ),
        (
            "Hindsight",
            "Long-term campaign memory and recall",
            bool(get_setting("HINDSIGHT_API_KEY"))
        ),
        (
            "Supabase",
            "Authentication and campaign database",
            bool(
                get_setting("SUPABASE_URL")
                and get_setting("SUPABASE_KEY")
            )
        )
    ]

    for name, description, configured in integrations:

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(name)
                st.caption(description)

            with col2:

                if configured:
                    st.success("Configured")

                else:
                    st.warning("Not configured")

    st.divider()

    st.info(
        "This version uses manually entered campaign data. "
        "Live Instagram, Facebook, LinkedIn, and YouTube account "
        "integrations are not connected."
    )


# =========================================================
# 17. SETTINGS
# =========================================================

elif st.session_state.page == "Settings":

    page_header(
        "Settings",
        "Application and account information."
    )

    st.subheader("Account")

    st.write(
        "**Email:**",
        user_email
    )

    st.write(
        "**User ID:**",
        user_id
    )

    st.subheader("AI Configuration")

    st.write(
        "**Application:**",
        APP_NAME
    )

    st.write(
        "**Groq model:**",
        MODEL_NAME
    )

    st.write(
        "**Hindsight bank:**",
        bank_id
    )

    st.subheader("Application information")

    st.write(
        "**Frontend:** Streamlit"
    )

    st.write(
        "**AI provider:** Groq"
    )

    st.write(
        "**Long-term memory:** Hindsight"
    )

    st.write(
        "**Database and authentication:** Supabase"
    )

    st.caption(
        "Each authenticated user is assigned a separate Hindsight memory bank."
    )


# =========================================================
# 18. FOOTER
# =========================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;padding:10px;color:#718477;">
        <b>SocialPulse AI</b><br>
        Memory-Powered Social Media Engagement Agent<br>
        <span style="font-size:12px;">
            Powered by Groq · Hindsight · Supabase
        </span>
    </div>
    """,
    unsafe_allow_html=True
)
