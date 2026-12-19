
import os
import streamlit as st
from supabase import create_client


def get_setting(name):
    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name)
    except Exception:
        return None


def get_supabase_client():

    # Create one client per Streamlit session.
    if "supabase_client" not in st.session_state:

        supabase_url = get_setting("SUPABASE_URL")
        supabase_key = get_setting("SUPABASE_KEY")

        if not supabase_url or not supabase_key:
            raise ValueError(
                "SUPABASE_URL or SUPABASE_KEY is missing. "
                "Check your .env file."
            )

        st.session_state.supabase_client = create_client(
            supabase_url,
            supabase_key
        )

    return st.session_state.supabase_client
