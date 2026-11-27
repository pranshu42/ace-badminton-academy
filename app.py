import streamlit as st
from supabase import create_client, Client
from datetime import date

st.set_page_config(page_title="ACE Badminton Academy", page_icon="🏸", layout="wide")

st.markdown("""
<style>
.stApp {background:#f4f7fb}
[data-testid="stSidebar"] {background:#102a43}
[data-testid="stSidebar"] * {color:white}
.hero {background:linear-gradient(110deg,#102a43,#1769aa);padding:24px;border-radius:16px;color:white;margin-bottom:18px}
.hero h1 {color:white;margin:0}
.metric-card {background:white;padding:16px;border-radius:12px;border:1px solid #e5edf5}
</style>
""", unsafe_allow_html=True)

def get_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_ANON_KEY"]
        return create_client(url, key)
    except Exception:
        st.error("Supabase secrets configure nahi hain. Streamlit app ke Secrets section mein SUPABASE_URL aur SUPABASE_ANON_KEY add karein.")
        st.stop()

supabase: Client = get_client()

def profile_for(user_id):
    res = supabase.table("profiles").select("*").eq("id", user_id).single().execute()
    return res.data

def login_screen():
    st.markdown('<div class="hero"><h1>🏸 ACE Badminton Academy</h1><p>Academy Management Portal</p></div>', unsafe_allow_html=True)
    st.subheader("Login")
    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", use_container_width=True)
    if submitted:
        try:
            auth = supabase.auth.sign_in_with_password({"email": email, "password": password})
            st.session_state["user"] = auth.user
            st.session_state["profile"] = profile_for(auth.user.id)
            st.rerun()
        except Exception as e:
            st.error("Login nahi hua. Email/password aur profile record check karein.")
            st.caption(str(e))

def logout():
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    for k in ["user", "profile"]:
        st.session_state.pop(k, None)
    st.rerun()

def rows(table, columns="*"):
    return supabase.table(table).select(columns).order("created_at", desc=True).execute().data or []

def admin_dashboard():
    students = rows("students")
    coaches = rows("coaches")
    payments = rows("fee_payments")
    paid = sum(float(x.get("amount") or 0) for x in payments if x.get("status") == "Paid")
    pending = sum(float(x.get("amount") or 0) for x in payments if x.get("status") == "Pending")
    a,b,c,d = st.columns(4)
    a.metric("Total Students", len(students))
    b.metric("Total Coaches", len(coaches))
    c.metric("Fees Collected", f"₹{paid:,.0f}")
    d.metric("Pending Fees", f"₹{pending:,.0f}")
    st.subheader("Academy Courts")
    cols = st.columns(3)
    for i in range(1,7):
        cols[(i-1)%3].info(f"🏸 Court C{i}")

def student_management():
    st.subheader("Student Management")
    with st.expander("➕ Add New Student", expanded=False):
        with st.form("add_student"):
            name = st.text_input("Student name *")
            age = st.number_input("Age", min_value=4, max_value=70, value=10)
            parent_name = st.text_input("Parent name")
            parent_mobile = st.text_input("Parent mobile")
            batch_id = st.text_input("Batch ID (optional)")
            court = st.selectbox("Court", [f"C{i}" for i in range(1,7)])
            monthly_fee = st.number_input("Monthly fee (₹)", min_value=0, step=100)
            save = st.form_submit_button("Save Student")
        if save:
            if not name.strip():
                st.warning("Student name required.")
            else:
                payload = {"name":name.strip(),"age":age,"parent_name":parent_name,
                           "parent_mobile":parent_mobile,"court":court,
                           "monthly_fee":monthly_fee}
                if batch_id.strip():
                    payload["batch_id"] = batch_id.strip()
                try:
                    supabase.table("students").insert(payload).execute()
                    st.success("Student added.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Save failed: {e}")
    data = rows("students")
    if data:
        st.dataframe(data, use_container_width=True, hide_index=True)
    else:
        st.info("Abhi koi student record nahi hai.")

def coach_management():
    st.subheader("Coach Management")
    with st.expander("➕ Add Coach"):
        with st.form("add_coach"):
            name = st.text_input("Coach name")
            mobile = st.text_input("Mobile")
            speciality = st.text_input("Speciality")
            submitted = st.form_submit_button("Save Coach")
        if submitted:
            if name.strip():
                try:
                    supabase.table("coaches").insert({"name":name.strip(),"mobile":mobile,"speciality":speciality}).execute()
                    st.success("Coach added.")
                    st.rerun()
                except Exception as e: st.error(str(e))
            else: st.warning("Coach name required.")
    data = rows("coaches")
    st.dataframe(data, use_container_width=True, hide_index=True) if data else st.info("No coaches added yet.")

def batch_management():
    st.subheader("Batch Management")
    with st.expander("➕ Create Batch"):
        with st.form("add_batch"):
            name = st.text_input("Batch name")
            timing = st.text_input("Timing", placeholder="6:00 AM - 7:00 AM")
            days = st.multiselect("Training days", ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"])
            submitted = st.form_submit_button("Create Batch")
        if submitted:
            if name.strip():
                try:
                    supabase.table("batches").insert({"name":name.strip(),"timing":timing,"days":days}).execute()
                    st.success("Batch created.")
                    st.rerun()
                except Exception as e: st.error(str(e))
            else: st.warning("Batch name required.")
    data = rows("batches")
    st.dataframe(data, use_container_width=True, hide_index=True) if data else st.info("No batches created.")

def attendance_page(role):
    st.subheader("Attendance")
    students = rows("students")
    if not students:
        st.info("Pehle students add karein.")
        return
    options = {f'{s["name"]} · {s.get("court","")}':s["id"] for s in students}
    chosen = st.selectbox("Student", list(options.keys()))
    att_date = st.date_input("Date", value=date.today())
    status = st.radio("Status", ["Present","Absent"], horizontal=True)
    if st.button("Save Attendance", type="primary"):
        try:
            supabase.table("attendance").upsert(
                {"student_id":options[chosen],"attendance_date":str(att_date),"status":status},
                on_conflict="student_id,attendance_date"
            ).execute()
            st.success("Attendance saved.")
        except Exception as e: st.error(f"Attendance save failed: {e}")
    st.divider()
    try:
        data = rows("attendance")
        st.dataframe(data, use_container_width=True, hide_index=True) if data else st.info("No attendance records.")
    except Exception as e: st.error(str(e))

def fees_page():
    st.subheader("Fees Management")
    students = rows("students")
    if not students:
        st.info("Pehle student add karein.")
        return
    options = {f'{s["name"]} · ₹{s.get("monthly_fee",0)}':s["id"] for s in students}
    with st.form("fee_form"):
        selected = st.selectbox("Student", list(options.keys()))
        month = st.text_input("Fee month", value=date.today().strftime("%Y-%m"))
        amount = st.number_input("Amount (₹)", min_value=1, step=100)
        status = st.selectbox("Status", ["Paid","Pending"])
        payment_date = st.date_input("Payment date", value=date.today())
        submitted = st.form_submit_button("Save Fee Record")
    if submitted:
        try:
            supabase.table("fee_payments").insert({"student_id":options[selected],"fee_month":month,
                "amount":amount,"status":status,"payment_date":str(payment_date)}).execute()
            st.success("Fee record saved.")
            st.rerun()
        except Exception as e: st.error(str(e))
    data = rows("fee_payments")
    st.dataframe(data, use_container_width=True, hide_index=True) if data else st.info("No fee records.")

def personal_view(role, user_id):
    st.subheader("My Academy")
    st.info("Parent/Student access ko unke linked student record tak limit kiya gaya hai. Admin ko Supabase ke profiles table mein parent_user_id ya student_user_id link karna hoga.")
    try:
        if role == "Parent":
            data = supabase.table("students").select("*").eq("parent_user_id",user_id).execute().data or []
        else:
            data = supabase.table("students").select("*").eq("student_user_id",user_id).execute().data or []
        if data:
            st.dataframe(data, use_container_width=True, hide_index=True)
            ids = [x["id"] for x in data]
            atts = supabase.table("attendance").select("*").in_("student_id",ids).execute().data or []
            st.subheader("Attendance")
            st.dataframe(atts, use_container_width=True, hide_index=True) if atts else st.info("No attendance yet.")
            fees = supabase.table("fee_payments").select("*").in_("student_id",ids).execute().data or []
            st.subheader("Fee records")
            st.dataframe(fees, use_container_width=True, hide_index=True) if fees else st.info("No fee records.")
        else:
            st.warning("Abhi aapka account kisi student record se link nahi hai. Academy Admin se contact karein.")
    except Exception as e: st.error(str(e))

def main_app():
    user = st.session_state["user"]
    profile = st.session_state.get("profile") or {}
    role = profile.get("role","Student")
    name = profile.get("full_name") or user.email
    with st.sidebar:
        st.markdown("## 🏸 ACE Academy")
        st.caption(f"{name} · {role}")
        st.divider()
        if st.button("Logout", use_container_width=True): logout()
        st.caption("6 Courts · ACE Badminton Academy")
    st.markdown(f'<div class="hero"><h1>ACE Badminton Academy</h1><p>Welcome, {name} · {role} Portal</p></div>', unsafe_allow_html=True)
    if role == "Admin":
        page = st.sidebar.radio("Menu",["Dashboard","Students","Coaches","Batches","Attendance","Fees","Courts"])
        if page=="Dashboard": admin_dashboard()
        elif page=="Students": student_management()
        elif page=="Coaches": coach_management()
        elif page=="Batches": batch_management()
        elif page=="Attendance": attendance_page(role)
        elif page=="Fees": fees_page()
        elif page=="Courts":
            st.subheader("Six Academy Courts")
            cols=st.columns(3)
            for i in range(1,7): cols[(i-1)%3].success(f"🏸 C{i} · Configured")
    elif role == "Coach":
        page=st.sidebar.radio("Menu",["Dashboard","Students","Attendance","Batches"])
        if page=="Dashboard":
            st.metric("Academy Courts",6)
            st.info("Coach portal ready. Students and attendance menu se manage karein.")
        elif page=="Students":
            data=rows("students"); st.dataframe(data,use_container_width=True,hide_index=True) if data else st.info("No students.")
        elif page=="Attendance": attendance_page(role)
        else:
            data=rows("batches"); st.dataframe(data,use_container_width=True,hide_index=True) if data else st.info("No batches.")
    elif role in ["Parent","Student"]:
        personal_view(role,user.id)

if "user" not in st.session_state:
    login_screen()
else:
    try:
        main_app()
    except Exception as e:
        st.error("App mein error aaya. Supabase SQL setup aur table permissions check karein.")
        st.caption(str(e))
