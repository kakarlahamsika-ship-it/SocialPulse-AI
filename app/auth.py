
import streamlit as st
from supabase_client import get_supabase_client


def show_auth_page():

    supabase = get_supabase_client()

    st.title("◎ SocialPulse AI")
    st.caption(
        "Your Memory-Powered Social Media Engagement Agent"
    )

    login_tab, signup_tab = st.tabs(
        ["Login", "Create Account"]
    )

    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not email or not password:

                st.error("Please enter your email and password.")

            else:

                try:

                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if response.user:

                        st.session_state.auth_user = {
                            "id": response.user.id,
                            "email": response.user.email
                        }

                        st.success("Login successful!")
                        st.rerun()

                except Exception:
                    st.error(
                        "Login failed. Check your email, password, "
                        "and email confirmation."
                    )

    with signup_tab:

        st.subheader("Create Your Account")

        with st.form("signup_form"):

            full_name = st.text_input("Full Name")

            signup_email = st.text_input("Email Address")

            signup_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_button:

            if not full_name.strip() or not signup_email.strip():
                st.error("Please complete all fields.")

            elif not signup_password:
                st.error("Please enter a password.")

            elif signup_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(signup_password) < 6:
                st.error("Password must contain at least 6 characters.")

            else:

                try:

                    response = supabase.auth.sign_up({
                        "email": signup_email.strip(),
                        "password": signup_password,
                        "options": {
                            "data": {
                                "full_name": full_name.strip()
                            }
                        }
                    })

                    if response.session and response.user:

                        st.session_state.auth_user = {
                            "id": response.user.id,
                            "email": response.user.email
                        }

                        st.success("Account created successfully!")
                        st.rerun()

                    else:

                        st.success(
                            "Account created! Please check your email "
                            "and confirm your account before logging in."
                        )

                except Exception:
                    st.error(
                        "Account creation failed. The email may already "
                        "be registered, or the password may not meet "
                        "your Supabase requirements."
                    )


def logout():

    try:
        get_supabase_client().auth.sign_out()
    except Exception:
        pass

    st.session_state.pop("auth_user", None)
    st.session_state.pop("supabase_client", None)

    st.rerun()
