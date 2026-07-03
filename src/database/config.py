import streamlit as st
import os

url = st.secrets.get("SUPABASE_URL", "")
key = st.secrets.get("SUPABASE_KEY", "")

# Flag to force local SQLite mode if credentials are templates/placeholders
use_sqlite = (
    url == "https://your-project-id.supabase.co" 
    or key == "your-supabase-anon-key" 
    or not url 
    or not key
)

if use_sqlite:
    from src.database.sqlite_fallback import SQLiteSupabaseClient
    supabase = SQLiteSupabaseClient()
else:
    try:
        from supabase import create_client, Client
        supabase = create_client(url, key)
    except Exception:
        from src.database.sqlite_fallback import SQLiteSupabaseClient
        supabase = SQLiteSupabaseClient()