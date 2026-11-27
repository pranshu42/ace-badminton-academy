import streamlit as st
from supabase import create_client, Client
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
from streamlit_cookies_controller import CookieController

APP_DIR = Path(__file__).parent
TZ = ZoneInfo('Asia/Kolkata')
COURTS = [f'C{i}' for i in range(1, 7)]
NAVY = '#123B35'
GOLD = '#F28C45'
INK = '#182B28'

st.set_page_config(page_title='ACE Badminton Academy', page_icon='🏸', layout='wide')
st.markdown(f'''<style>
:root {{
  color-scheme: light;
  --ace-primary:{NAVY}; --ace-accent:{GOLD}; --ace-ink:{INK};
}}
html, body, [data-testid="stAppViewContainer"], .stApp {{
  background:#F7FAF8 !important; color:{INK} !important;
}}
[data-testid="stHeader"] {{background:rgba(247,250,248,.96) !important;}}
.block-container {{max-width:1180px; padding-top:1.5rem; padding-bottom:3rem;}}
/* Force readable dark text across Streamlit widgets, including inherited dark themes */
[data-testid="stAppViewContainer"] *:not(svg):not(path) {{color:{INK};}}
h1,h2,h3,h4,h5,h6,p,li,label,.stMarkdown,.stCaption {{color:{INK} !important;}}
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label {{color:{INK} !important;}}
section[data-testid="stSidebar"] {{background:linear-gradient(180deg,#123B35 0%,#1B5148 100%) !important;}}
section[data-testid="stSidebar"] * {{color:#FFFFFF !important;}}
div.stButton>button, div.stDownloadButton>button {{
  background:{NAVY} !important; color:#FFFFFF !important;
  border:2px solid {GOLD} !important; border-radius:12px !important;
  min-height:2.8rem; font-weight:700;
}}
div.stButton>button p, div.stButton>button span {{color:#FFFFFF !important;}}
div.stButton>button:hover {{background:#1B5148 !important; color:#FFFFFF !important;}}
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stDateInput input,.stTimeInput input {{
  background:#FFFFFF !important; color:#182B28 !important;
  -webkit-text-fill-color:#182B28 !important; border:1px solid #B8CBC5 !important;
  border-radius:10px !important;
}}
[data-baseweb="select"] > div {{background:#FFFFFF !important; color:#182B28 !important; border-color:#B8CBC5 !important;}}
[data-baseweb="select"] input {{color:#182B28 !important;}}
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label {{color:{INK} !important;}}
[data-testid="stMetric"] {{background:#FFFFFF; border:1px solid #DCE8E3; border-radius:14px; padding:15px;}}
[data-testid="stMetricLabel"] p {{color:#526B64 !important;}}
[data-testid="stMetricValue"] {{color:{NAVY} !important; font-weight:800;}}
[data-testid="stTabs"] button[role="tab"] {{color:#36534B !important;}}
[data-testid="stTabs"] button[aria-selected="true"] {{color:{NAVY} !important; border-bottom:3px solid {GOLD} !important; font-weight:750;}}
[data-testid="stAlert"] {{border-radius:12px;}}
.ace-brand {{display:flex; align-items:center; gap:16px; padding:18px 20px; margin-bottom:20px;
 background:linear-gradient(110deg,#123B35 0%,#1B5148 75%,#24665A 100%);
 border:1px solid {GOLD}; border-radius:16px; box-shadow:0 8px 22px rgba(18,59,53,.12);}}
.ace-brand h1 {{color:#FFFFFF !important; margin:0; font-size:clamp(1.25rem,3vw,2rem); font-weight:850;}}
.ace-brand p {{color:#F2F7F4 !important; margin:5px 0 0 0;}}
.ace-kicker {{color:#FFC18F !important; text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; font-weight:800;}}
.ace-title {{color:{NAVY} !important; font-weight:850;}}
@media (max-width:700px) {{
 .block-container {{padding:1rem .8rem 2rem .8rem;}}
 .ace-brand {{padding:14px; gap:10px;}}
}}
</style>''', unsafe_allow_html=True)



def get_client():
    url = st.secrets.get('SUPABASE_URL', '')
    key = st.secrets.get('SUPABASE_ANON_KEY', '')
    if not url or not key:
        return None
    return create_client(url, key)


def db():
    if 'supabase' not in st.session_state:
        st.session_state.supabase = get_client()
    return st.session_state.supabase


def cookie_manager():
    # Browser cookies survive Streamlit reruns and page refreshes.
    if 'ace_cookie_controller' not in st.session_state:
        st.session_state.ace_cookie_controller = CookieController(key='ace_auth_cookies')
    return st.session_state.ace_cookie_controller


def save_auth_cookies(session):
    if not session:
        return
    try:
        cookies = cookie_manager()
        # Refresh token is required by Supabase to renew an expired access token.
        cookies.set('ace_access_token', session.access_token, max_age=60 * 60 * 24 * 30)
        cookies.set('ace_refresh_token', session.refresh_token, max_age=60 * 60 * 24 * 30)
    except Exception:
        pass


def clear_auth_cookies():
    try:
        cookies = cookie_manager()
        cookies.remove('ace_access_token')
        cookies.remove('ace_refresh_token')
    except Exception:
        pass


def restore_login_from_cookie():
    if current_user():
        return True
    try:
        cookies = cookie_manager()
        # CookieController is a Streamlit component: on its first render the
        # browser value can be None. Do not show the login form yet; let the
        # component finish loading and trigger its normal Streamlit rerun.
        all_cookies = cookies.getAll()
        if all_cookies is None:
            st.info('Cookie Test: Browser से Cookie अभी प्राप्त नहीं हुई (लोडिंग बाकी है)।')
            return None
        if not isinstance(all_cookies, dict):
            st.warning(f'Cookie Test: Browser response dictionary नहीं है: {type(all_cookies).__name__}')
            return False
        access_token = all_cookies.get('ace_access_token')
        refresh_token = all_cookies.get('ace_refresh_token')
        st.info(
            'Cookie Test — Access Cookie: '
            + ('मिली' if bool(access_token) else 'नहीं मिली')
            + ' | Refresh Cookie: '
            + ('मिली' if bool(refresh_token) else 'नहीं मिली')
        )
        if not access_token or not refresh_token:
            return False
        client = db()
        if not client:
            return False
        auth_result = client.auth.set_session(access_token, refresh_token)
        session = getattr(auth_result, 'session', None)
        if session:
            st.session_state.access_token = session.access_token
            save_auth_cookies(session)
        user = getattr(auth_result, 'user', None)
        if not user:
            user = client.auth.get_user().user
        profile = client.table('profiles').select('*').eq('id', user.id).single().execute().data
        st.session_state.user = profile
        return True
    except Exception as e:
        # Keep stored cookies on temporary network/profile errors so a transient
        # failure does not permanently sign the user out.
        st.warning(f'पिछला Login Session restore नहीं हो पाया: {str(e)[:180]}')
        return False


def logo_header():
    logo = APP_DIR / 'assets' / 'ace_logo.png'
    c1, c2 = st.columns([1, 5], vertical_alignment='center')
    with c1:
        if logo.exists():
            st.image(str(logo), width=105)
        else:
            st.markdown('🏸')
    with c2:
        st.markdown('''
        <div class="ace-brand">
          <div>
            <div class="ace-kicker">Train • Play • Achieve</div>
            <h1>ACE BADMINTON ACADEMY</h1>
            <p>Smart Court Booking · Membership · Pay &amp; Play</p>
          </div>
        </div>
        ''', unsafe_allow_html=True)


def money(v):
    try: return f'₹{float(v):,.0f}'
    except: return '₹0'


def current_user(): return st.session_state.get('user')

def is_admin(): return bool(current_user() and current_user().get('role') == 'admin')

def sign_out():
    clear_auth_cookies()
    try: db().auth.sign_out()
    except: pass
    for k in ['user','access_token','supabase']:
        st.session_state.pop(k, None)
    st.rerun()


def login_screen():
    logo_header()
    st.markdown('<h2 style="text-align:center;color:#071B36;margin-bottom:4px">Welcome to ACE Academy</h2><p style="text-align:center;color:#64748b;margin-top:0">अपने अकाउंट में Login करें या नया Member अकाउंट बनाएँ</p>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(['🔐 Login', '✨ New Member Registration'])
    with tab1:
        kind = st.radio('Login type', ['Admin / Staff', 'Monthly / Court Member', 'Pay & Play'], horizontal=False)
        login = st.text_input('Admin email' if kind == 'Admin / Staff' else ('Mobile number' if kind == 'Pay & Play' else 'Member ID'))
        password = st.text_input('Password', type='password')
        if st.button('Login', use_container_width=True):
            client = db()
            if not client:
                st.error('पहले Streamlit Secrets में Supabase URL और Anon Key डालें।')
            elif not login or not password:
                st.warning('Login और password भरें।')
            else:
                try:
                    identity = login.strip().lower()
                    if kind == 'Pay & Play':
                        digits = ''.join(ch for ch in identity if ch.isdigit())
                        identity = f'{digits}@payplay.aceacademy.in'
                    elif kind == 'Monthly / Court Member':
                        identity = f'{identity}@member.aceacademy.in'
                    result = client.auth.sign_in_with_password({'email': identity, 'password': password})
                    st.session_state.access_token = result.session.access_token
                    save_auth_cookies(result.session)
                    st.info('Cookie Test: Login के समय Access और Refresh Cookie सेव करने का आदेश भेज दिया गया है। Refresh करके ऊपर का Cookie Test देखें।')
                    p = client.table('profiles').select('*').eq('id', result.user.id).single().execute().data
                    st.session_state.user = p
                    st.rerun()
                except Exception as e:
                    st.error(f"Login में असली समस्या: {str(e)}")
    with tab2:
        st.info('नया अकाउंट बनाते समय सही Membership Type चुनें। Member ID Admin द्वारा allot की जा सकती है।')
        typ = st.selectbox('Account type', ['Pay & Play', 'Court Membership', 'Monthly Membership'])
        name = st.text_input('पूरा नाम', key='reg_name')
        mobile = st.text_input('Mobile number', key='reg_mobile')
        mid = st.text_input('Member ID (Monthly/Court members के लिए, यदि Admin ने दी है)', key='reg_mid')
        pw = st.text_input('Password बनाएँ', type='password', key='reg_pw')
        pw2 = st.text_input('Password दोबारा लिखें', type='password', key='reg_pw2')
        if st.button('Register', use_container_width=True):
            client = db()
            digits = ''.join(ch for ch in mobile if ch.isdigit())
            if not client: st.error('Supabase configure करें।')
            elif not name or len(digits) < 10 or len(pw) < 8: st.warning('नाम, सही मोबाइल और कम-से-कम 8 अक्षर का password जरूरी है।')
            elif pw != pw2: st.error('दोनों password अलग हैं।')
            elif typ != 'Pay & Play' and not mid.strip(): st.warning('Monthly/Court Member के लिए Member ID जरूरी है।')
            else:
                email = f'{digits}@payplay.aceacademy.in' if typ == 'Pay & Play' else f'{mid.strip().lower()}@member.aceacademy.in'
                try:
                    # Separate client prevents registration from replacing the current admin session.
                    reg_client = create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_ANON_KEY'])
                    res = reg_client.auth.sign_up({'email': email, 'password': pw, 'options': {'data': {'full_name': name, 'mobile': digits, 'account_type': typ, 'member_code': (mid.strip() if mid.strip() else '')}}})
                    if res.user:
                        st.success('Registration request भेज दी गई। Email confirmation बंद होना चाहिए या Admin को Supabase में user confirm करना होगा। अब Login करें।')
                    else: st.error('Account create नहीं हुआ।')
                except Exception as e: st.error(f'Registration नहीं हो पंजी: {str(e)}')
    st.caption('नोट: Login credentials सुरक्षित रखें। Mobile number + password account ownership का पूर्ण प्रमाण नहीं है; password किसी के साथ साझा न करें।')


def q(table, select='*'):
    return db().table(table).select(select)


def log_action(action, detail=''):
    try:
        db().table('audit_logs').insert({'actor_id': current_user()['id'], 'action': action, 'detail': detail}).execute()
    except: pass


def court_schedule(day):
    # Monday-Saturday: customer hours 05-11 and 19-23; 11-19 admin-only. Sunday: 05-23.
    slots=[]
    for h in range(5,23):
        if day.weekday()==6 or h < 11 or h >= 19:
            slots.append((time(h), time(h+1)))
    return slots


def block_applies_to_slot(block, day, slot_start, slot_end):
    """Old blocks with NULL times block the whole day; timed blocks block overlaps only."""
    if not (str(block.get('start_date')) <= str(day) <= str(block.get('end_date'))):
        return False
    start_value = block.get('start_time')
    end_value = block.get('end_time')
    if not start_value or not end_value:
        return True
    try:
        block_start = time.fromisoformat(str(start_value)[:8])
        block_end = time.fromisoformat(str(end_value)[:8])
        return block_start < slot_end and block_end > slot_start
    except ValueError:
        return True


def monthly_reservation_applies_to_slot(reservation, day, slot_start, slot_end):
    """Timed monthly reservations block only overlapping slots; legacy NULL times block all day."""
    if not (str(reservation.get('start_date')) <= str(day) <= str(reservation.get('end_date'))):
        return False
    if str(day) in [str(x) for x in (reservation.get('released_dates') or [])]:
        return False
    start_value = reservation.get('start_time')
    end_value = reservation.get('end_time')
    if not start_value or not end_value:
        return True
    try:
        reserve_start = time.fromisoformat(str(start_value)[:8])
        reserve_end = time.fromisoformat(str(end_value)[:8])
        return reserve_start < slot_end and reserve_end > slot_start
    except ValueError:
        return True


def admin_dashboard():
    st.subheader('Admin Dashboard')
    today = date.today()
    try:
        now_local=datetime.now(TZ)
        db().table('bookings').update({'status':'completed'}).lt('booking_date',str(today)).eq('status','booked').execute()
        db().table('bookings').update({'status':'completed'}).eq('booking_date',str(today)).lte('end_time',now_local.strftime('%H:%M:%S')).eq('status','booked').execute()
    except: pass
    try:
        bookings = q('bookings').gte('booking_date', str(today)).lte('booking_date', str(today)).execute().data or []
        profiles = q('profiles').execute().data or []
        blocks = q('court_blocks').lte('start_date', str(today)).gte('end_date', str(today)).execute().data or []
        tx = q('payments').gte('created_at', datetime.combine(today,time.min).isoformat()).execute().data or []
    except Exception as e:
        st.error('Database read error. SQL setup और Supabase Secrets जाँचें।'); st.exception(e); return
    booked = len([b for b in bookings if b.get('status') not in ('cancelled','no_show')])
    income = sum(float(x.get('amount') or 0) for x in tx if x.get('payment_status')=='paid')
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('आज की बुकिंग', booked); c2.metric('आज की कमाई', money(income)); c3.metric('आज Block Courts', len(blocks)); c4.metric('कुल Members', len(profiles))
    st.markdown('#### आज का Court Status')
    d = st.date_input('तारीख', value=today, key='dash_date')
    try:
        bs=q('bookings').eq('booking_date',str(d)).execute().data or []
        bl=q('court_blocks').lte('start_date',str(d)).gte('end_date',str(d)).execute().data or []
        rows=[]
        for court in COURTS:
            court_bookings=[b for b in bs if b['court']==court and b['status'] not in ('cancelled','no_show')]
            court_blocks=[b for b in bl if b['court']==court and block_applies_to_slot(b, d, time(0, 0), time(23, 59))]
            rows.append({'Court':court,'Bookings':len(court_bookings),'Block': 'हाँ' if court_blocks else 'नहीं','Status':'Booked' if court_bookings else ('Blocked' if court_blocks else 'Available')})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.markdown('#### Daily Slot Grid (C1–C6)')
        try:
            grid=[]
            for hh in range(5,23):
                for cc in COURTS:
                    bb=next((x for x in bs if x['court']==cc and x['start_time'][:2]==f'{hh:02d}' and x['status'] not in ('cancelled','no_show')),None)
                    blocked_slot=any(x['court']==cc and block_applies_to_slot(x, d, time(hh), time(hh+1)) for x in bl)
                    reserved_slot=False
                    try:
                        reserved_slot=any(x['court']==cc and monthly_reservation_applies_to_slot(x, d, time(hh), time(hh+1)) for x in q('monthly_reservations').lte('start_date',str(d)).gte('end_date',str(d)).execute().data or [])
                    except: pass
                    grid.append({'Time':f'{hh:02d}:00–{hh+1:02d}:00','Court':cc,'Status':('Booked' if bb else ('Blocked' if blocked_slot else ('Monthly Reserved' if reserved_slot else 'Available'))),'Member':(bb.get('customer_name') if bb else '')})
            st.dataframe(pd.DataFrame(grid),use_container_width=True,hide_index=True)
        except: pass
        st.markdown('#### आज आने वाले Members / Bookings')
        if bs: st.dataframe(pd.DataFrame([{k:b.get(k) for k in ['booking_date','start_time','end_time','court','customer_name','booking_type','status','amount']} for b in bs]),use_container_width=True,hide_index=True)
        else: st.info('आज अभी कोई booking नहीं है।')
    except Exception as e: st.warning(str(e))
    st.markdown('#### Member Balances')
    try:
        st.dataframe(pd.DataFrame([{k:p.get(k) for k in ['member_code','full_name','mobile','account_type','court_hours_balance','ace_coins','membership_expiry','is_active']} for p in profiles]),use_container_width=True,hide_index=True)
    except: pass


def member_dashboard():
    u=current_user(); st.subheader(f"नमस्ते, {u.get('full_name','Member')}!")
    a,b,c=st.columns(3)
    a.metric('Court Hours Balance', u.get('court_hours_balance',0) or 0)
    b.metric('ACE Coins', u.get('ace_coins',0) or 0)
    c.metric('Membership', u.get('account_type','—'))
    if u.get('membership_expiry'): st.info(f"Membership Expiry: {u['membership_expiry']}")
    st.markdown('#### आपकी Recent Bookings')
    try:
        rows=q('bookings').eq('member_id',u['id']).order('booking_date',desc=True).limit(30).execute().data or []
        if rows:
            st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
            cancellable=[x for x in rows if x.get('status')=='booked']
            if cancellable:
                bmap={f"#{x['id']} {x['booking_date']} {x['start_time']} {x['court']}":x for x in cancellable}
                picked=st.selectbox('अपनी Booking Cancel करें (कम-से-कम 4 घंटे पहले)',list(bmap),key='member_cancel_pick')
                if st.button('Cancel My Booking'):
                    try:
                        db().rpc('ace_cancel_booking',{'p_booking_id':bmap[picked]['id']}).execute()
                        st.success('Booking cancel हो गई।'); st.rerun()
                    except Exception as e: st.error(str(e))
        else: st.info('अभी कोई booking नहीं है।')
    except Exception as e: st.warning(str(e))


def booking_page(admin=False):
    st.subheader('Court Booking')
    u=current_user()
    d=st.date_input('Booking Date', value=date.today(), min_value=date.today())
    slots=court_schedule(d)
    if not slots: st.warning('इस तारीख के लिए कोई customer booking slot उपलब्ध नहीं है।'); return
    slot_labels=[f'{s.strftime("%I:%M %p")} – {e.strftime("%I:%M %p")}' for s,e in slots]
    chosen=st.selectbox('Time Slot',slot_labels)
    idx=slot_labels.index(chosen); start,end=slots[idx]
    if not admin and d.weekday()!=6 and start.hour>=11 and start.hour<19:
        st.error('सोमवार–शनिवार 11 AM से 7 PM तक केवल Admin booking कर सकता है।'); return
    try:
        all_b=q('court_bookings_public').eq('booking_date',str(d)).execute().data or []
        all_blocks=q('court_blocks').lte('start_date',str(d)).gte('end_date',str(d)).execute().data or []
        monthly_res=q('monthly_reservations_public').lte('start_date',str(d)).gte('end_date',str(d)).execute().data or []
    except Exception as e: st.error(str(e)); return
    available=[]
    for court in COURTS:
        blocked=any(x['court']==court and block_applies_to_slot(x, d, start, end) for x in all_blocks)
        reserved=any(x['court']==court and monthly_reservation_applies_to_slot(x, d, start, end) for x in monthly_res)
        occupied=any(x['court']==court and x['start_time']==start.strftime('%H:%M:%S') and x['status'] not in ('cancelled','no_show') for x in all_b)
        if not blocked and not occupied and (admin or not reserved): available.append(court)
    if not available:
        st.warning('इस समय कोई Court Available नहीं है।')
        if not admin and st.button('Waiting List में नाम जोड़ें'):
            try:
                db().table('waitlist').insert({'member_id':u['id'],'customer_name':u.get('full_name','Member'),'booking_date':str(d),'start_time':start.strftime('%H:%M:%S'),'court_preference':'Any'}).execute()
                st.success('आप Waiting List में जुड़ गए हैं। Admin इसे देख सकेगा।')
            except Exception as e: st.error(str(e))
        return
    chosen_courts=st.multiselect('Court चुनें (Court Membership में multiple courts चुन सकते हैं)',available,default=[available[0]])
    if not admin and u.get('account_type')=='Monthly Membership':
        st.info('Monthly Membership में Admin ही court allocate करेगा। कृपया reception पर संपर्क करें।'); return
    typ= u.get('account_type','Pay & Play') if not admin else st.selectbox('Booking Type',['Pay & Play','Court Membership','Monthly Membership','Admin / Special'])
    member_name=u.get('full_name','') if not admin else st.text_input('Customer / Member Name')
    member_id=u.get('id') if not admin else None
    rate=250.0
    if admin:
        rate=float(st.number_input('Rate per court/hour (₹)',min_value=0.0,value=250.0,step=10.0))
    else:
        try:
            setting=q('settings').eq('key','pay_play_rate').single().execute().data
            rate=float(setting['value']) if setting else 250.0
        except: rate=250.0
    redeem_coins=False
    if not admin and typ=='Pay & Play' and int(u.get('ace_coins') or 0)>=250:
        redeem_coins=st.checkbox('250 ACE Coins इस्तेमाल करके 1 Court Hour free लें (हर selected court के लिए 250 coins)')
    total=(0 if redeem_coins else rate)*len(chosen_courts)
    st.write(f'कुल Courts: **{len(chosen_courts)}** | कुल राशि: **{money(total)}**')
    pay_mode=st.selectbox('Payment Mode',['Cash / At Academy','Online (Gateway बाद में जोड़ेंगे)'])
    if st.button('Confirm Booking',use_container_width=True):
        if not chosen_courts: st.error('कम-से-कम एक court चुनें।'); return
        if not admin and typ=='Court Membership' and int(u.get('court_hours_balance') or 0)<len(chosen_courts): st.error('आपके पास चुने गए Courts के लिए पर्याप्त hours नहीं हैं।'); return
        if redeem_coins and int(u.get('ace_coins') or 0)<250*len(chosen_courts): st.error('इतने Courts के लिए पर्याप्त ACE Coins नहीं हैं।'); return
        if pay_mode.startswith('Online'): st.warning('Online payment gateway अभी configure नहीं है। Cash / At Academy चुनें या Admin से संपर्क करें।'); return
        try:
            for court in chosen_courts:
                booking_type = 'ACE Coins' if (not admin and typ=='Pay & Play' and redeem_coins) else typ
                booking_amount = 0 if booking_type=='ACE Coins' or typ=='Court Membership' else rate
                payload={'member_id':member_id,'customer_name':member_name,'booking_date':str(d),'start_time':start.strftime('%H:%M:%S'),'end_time':end.strftime('%H:%M:%S'),'court':court,'booking_type':booking_type,'amount':booking_amount,'payment_status':'pending' if booking_amount>0 else 'paid','status':'booked','created_by':u['id']}
                created=db().table('bookings').insert(payload).execute().data[0]
                if booking_amount>0:
                    db().table('payments').insert({'booking_id':created['id'],'member_id':member_id,'amount':booking_amount,'payment_mode':'cash_pending','payment_status':'pending','description':f'{court} booking {d}'}).execute()
            log_action('booking_created',f'{d} {chosen_courts} {chosen}')
            st.success('Booking save हो गई। Cash payment Admin confirm करेगा। Court Membership hours / Coin redemption database में deduct होंगे।')
            st.rerun()
        except Exception as e: st.error('Booking save नहीं हुई: '+str(e)[:180])


def admin_tools():
    st.subheader('Admin Controls')
    tabs=st.tabs(['Court Block / Unblock','Member Management','Bookings & Status','Rates & Reports','Refunds / Waitlist','Activity Log'])
    with tabs[0]:
        st.markdown('#### Court Block / Unblock')
        court=st.selectbox('Court',COURTS)
        sd=st.date_input('Start Date',date.today(),key='block_start')
        ed=st.date_input('End Date',date.today(),key='block_end')
        start_block_time=st.time_input('Start Time',value=time(14, 0),key='block_start_time')
        end_block_time=st.time_input('End Time',value=time(16, 0),key='block_end_time')
        reason=st.text_input('Reason (optional)')
        st.caption('चुनी गई तारीखों के दौरान केवल इस समय के overlap वाले booking slots Block होंगे। पुराने NULL-time Blocks पूरे दिन Block रहेंगे।')
        if st.button('Block Court'):
            if ed<sd:
                st.error('End Date, Start Date से पहले नहीं हो सकती।')
            elif start_block_time >= end_block_time:
                st.error('End Time, Start Time के बाद होनी चाहिए।')
            else:
                try:
                    block_payload={'court':court,'start_date':str(sd),'end_date':str(ed),'start_time':start_block_time.strftime('%H:%M:%S'),'end_time':end_block_time.strftime('%H:%M:%S'),'reason':reason,'created_by':current_user()['id']}
                    db().table('court_blocks').insert(block_payload).execute()
                    log_action('court_blocked',f'{court} {sd}-{ed} {start_block_time}-{end_block_time}')
                    st.success(f'{court} {sd} से {ed} तक रोज {start_block_time.strftime("%I:%M %p")}–{end_block_time.strftime("%I:%M %p")} Block कर दिया गया।')
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        st.markdown('#### Monthly Member Court Reservation')
        try:
            members=q('profiles').select('*').eq('account_type','Monthly Membership').execute().data or []
            if members:
                mopts={f"{m.get('full_name')} | {m.get('member_code') or m.get('mobile')}":m for m in members}
                msel=st.selectbox('Monthly Member',list(mopts),key='monthly_member_pick'); mm=mopts[msel]
                rcourt=st.selectbox('Reserved Court',COURTS,key='monthly_res_court')
                rs=st.date_input('Reservation Start',date.today(),key='monthly_res_start')
                re=st.date_input('Reservation End',date.today()+timedelta(days=29),key='monthly_res_end')
                rstart=st.time_input('Daily Reservation Start Time',value=time(5,0),key='monthly_res_start_time')
                rend=st.time_input('Daily Reservation End Time',value=time(6,0),key='monthly_res_end_time')
                st.caption('यह Court चुनी गई तारीखों में रोज़ केवल इसी समय के लिए Reserved रहेगा। बाकी समय सभी के लिए Available रहेगा।')
                if st.button('Save Monthly Court Reservation'):
                    if re<rs:
                        st.error('End date गलत है।')
                    elif rstart>=rend:
                        st.error('End Time, Start Time के बाद होनी चाहिए।')
                    else:
                        try:
                            existing=q('monthly_reservations').eq('court',rcourt).lte('start_date',str(re)).gte('end_date',str(rs)).execute().data or []
                            overlap=False
                            for old_res in existing:
                                old_start=old_res.get('start_time')
                                old_end=old_res.get('end_time')
                                if not old_start or not old_end:
                                    overlap=True
                                    break
                                old_start=time.fromisoformat(str(old_start)[:8])
                                old_end=time.fromisoformat(str(old_end)[:8])
                                if old_start < rend and old_end > rstart:
                                    overlap=True
                                    break
                            if overlap:
                                st.error('इस Court के चुने गए तारीख और समय में पहले से Monthly Reservation मौजूद है।')
                            else:
                                db().table('monthly_reservations').insert({
                                    'member_id':mm['id'],'court':rcourt,'start_date':str(rs),'end_date':str(re),
                                    'start_time':rstart.strftime('%H:%M:%S'),'end_time':rend.strftime('%H:%M:%S'),
                                    'created_by':current_user()['id']
                                }).execute()
                                log_action('monthly_court_reserved',f"{mm['id']} {rcourt} {rs}-{re} {rstart}-{rend}")
                                st.success(f'{rcourt} रोज़ {rstart.strftime("%I:%M %p")}–{rend.strftime("%I:%M %p")} तक {rs} से {re} तक reserve हो गया।')
                                st.rerun()
                        except Exception as e:
                            st.error('Reservation save नहीं हुई: '+str(e)[:220])
                resv=q('monthly_reservations').gte('end_date',str(date.today())).execute().data or []
                if resv:
                    st.dataframe(pd.DataFrame(resv),use_container_width=True,hide_index=True)
                    rid=st.selectbox('Reservation to release/edit', [x['id'] for x in resv],key='release_res_id')
                    rdate=st.date_input('इस तारीख को दूसरों के लिए Available करें',date.today(),key='release_res_date')
                    if st.button('Release Court for This Date'):
                        rr=next(x for x in resv if x['id']==rid)
                        dates=[str(x) for x in (rr.get('released_dates') or [])]
                        if str(rdate) not in dates: dates.append(str(rdate))
                        db().table('monthly_reservations').update({'released_dates':dates}).eq('id',rid).execute()
                        log_action('monthly_reservation_released',f"{rr['court']} {rdate}"); st.success('इस दिन Court available कर दिया गया।')
            else: st.info('पहले Monthly Member का account बनाएं।')
        except Exception as e: st.caption('Monthly reservation table उपलब्ध होने पर controls दिखेंगे: '+str(e)[:150])
        st.markdown('#### Active / Future Blocks')
        try:
            blocks=q('court_blocks').gte('end_date',str(date.today())).order('start_date').execute().data or []
            if blocks:
                st.dataframe(pd.DataFrame(blocks),use_container_width=True,hide_index=True)
                bid=st.selectbox('Unblock record ID',[x['id'] for x in blocks])
                if st.button('Unblock Selected'):
                    db().table('court_blocks').delete().eq('id',bid).execute(); log_action('court_unblocked',str(bid)); st.success('Unblocked'); st.rerun()
        except Exception as e: st.warning(str(e))
    with tabs[1]:
        with st.expander('➕ Add New Member', expanded=True):
            st.markdown('नया Member यहीं से बनाएँ। Monthly/Court Member के लिए Member ID जरूरी है।')
            add_type = st.selectbox('New Member Account Type', ['Monthly Membership', 'Court Membership', 'Pay & Play'], key='admin_add_type')
            add_name = st.text_input('New Member Full Name', key='admin_add_name')
            add_mobile = st.text_input('New Member Mobile Number', key='admin_add_mobile')
            add_mid = st.text_input('New Member ID (Monthly/Court)', key='admin_add_mid')
            add_pw = st.text_input('Initial Password (कम-से-कम 8 अक्षर)', type='password', key='admin_add_pw')
            add_pw2 = st.text_input('Confirm Initial Password', type='password', key='admin_add_pw2')
            if st.button('Create New Member', key='admin_create_member', use_container_width=True):
                digits = ''.join(ch for ch in add_mobile if ch.isdigit())
                if not add_name.strip() or len(digits) < 10:
                    st.warning('पूरा नाम और सही 10 अंकों का मोबाइल नंबर भरें।')
                elif len(add_pw) < 8:
                    st.warning('Password कम-से-कम 8 अक्षर का होना चाहिए।')
                elif add_pw != add_pw2:
                    st.error('दोनों Password एक जैसे नहीं हैं।')
                elif add_type != 'Pay & Play' and not add_mid.strip():
                    st.warning('Monthly/Court Member के लिए Member ID जरूरी है।')
                else:
                    try:
                        alias = f'{digits}@payplay.aceacademy.in' if add_type == 'Pay & Play' else f'{add_mid.strip().lower()}@member.aceacademy.in'
                        reg_client = create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_ANON_KEY'])
                        created = reg_client.auth.sign_up({'email': alias, 'password': add_pw, 'options': {'data': {'full_name': add_name.strip(), 'mobile': digits, 'account_type': add_type, 'member_code': add_mid.strip() if add_mid.strip() else ''}}})
                        if created.user:
                            st.success(f'Member account create request सफल। Member ID: {add_mid.strip() if add_mid.strip() else digits}. अब Member इस ID / Mobile और दिए गए Password से Login कर सकता है।')
                            st.info('अगर Supabase में Email Confirmation ON है, तो पहले उसे OFF करें। इस ऐप में Email Alias से Login होता है।')
                            log_action('member_created', f'{add_type}: {add_mid.strip() or digits}')
                        else:
                            st.error('Member account create नहीं हुआ। Supabase Auth Users में जाँचें।')
                    except Exception as e:
                        st.error(f'Member create नहीं हुआ: {str(e)[:250]}')
        st.divider()
        st.markdown('#### Member Search / Update')
        term=st.text_input('Member ID, नाम या Mobile से खोजें')
        if st.button('Search Member'):
            try:
                data=q('profiles').or_(f'member_code.ilike.%{term}%,full_name.ilike.%{term}%,mobile.ilike.%{term}%').execute().data or []
                st.session_state.search_members=data
            except Exception as e: st.error(str(e))
        matches=st.session_state.get('search_members',[])
        if matches:
            options={f"{x.get('full_name')} | {x.get('member_code')} | {x.get('mobile')}":x for x in matches}
            sel=st.selectbox('Member',list(options)); m=options[sel]
            new_hours=st.number_input('Court Hours Balance',min_value=0,value=int(m.get('court_hours_balance') or 0))
            new_coins=st.number_input('ACE Coins',min_value=0,value=int(m.get('ace_coins') or 0))
            active=st.checkbox('Account Active',value=bool(m.get('is_active',True)))
            expiry=st.date_input('Membership Expiry',value=date.fromisoformat(m['membership_expiry']) if m.get('membership_expiry') else date.today())
            if st.button('Save Member Changes'):
                db().table('profiles').update({'court_hours_balance':new_hours,'ace_coins':new_coins,'is_active':active,'membership_expiry':str(expiry)}).eq('id',m['id']).execute(); log_action('member_adjusted',m['id']); st.success('Member updated')
        st.caption('Bonus hours/coins का reason hour_ledger / coin_ledger में audit के लिए दर्ज करें।')
    with tabs[2]:
        st.markdown('#### Booking Management')
        bd=st.date_input('Booking Date Filter',date.today(),key='book_filter')
        try:
            bs=q('bookings').eq('booking_date',str(bd)).order('start_time').execute().data or []
            if bs:
                st.dataframe(pd.DataFrame(bs),use_container_width=True,hide_index=True)
                ids={f"#{x['id']} {x['court']} {x['start_time']} {x['customer_name']} [{x['status']}]":x for x in bs}
                pick=st.selectbox('Select Booking',list(ids)); b=ids[pick]
                status=st.selectbox('New Status',['booked','completed','cancelled','no_show'],index=['booked','completed','cancelled','no_show'].index(b['status']) if b['status'] in ['booked','completed','cancelled','no_show'] else 0)
                if st.button('Update Booking Status'):
                    db().table('bookings').update({'status':status}).eq('id',b['id']).execute(); log_action('booking_status_changed',f"{b['id']} -> {status}"); st.success('Status updated'); st.rerun()
            else: st.info('इस तारीख की booking नहीं है।')
            st.markdown('#### Pending Cash Payments')
            pending=q('payments').eq('payment_status','pending').order('created_at').limit(100).execute().data or []
            if pending:
                pmap={f"#{x['id']} {x.get('description')} {money(x.get('amount'))}":x for x in pending}
                psel=st.selectbox('Payment to confirm',list(pmap),key='payment_pick'); pp=pmap[psel]
                if st.button('Mark Payment Paid'):
                    db().table('payments').update({'payment_status':'paid','payment_mode':'cash'}).eq('id',pp['id']).execute()
                    db().table('bookings').update({'payment_status':'paid'}).eq('id',pp['booking_id']).execute()
                    log_action('payment_marked_paid',str(pp['id'])); st.success('Payment marked paid; eligible Pay & Play coins credited.'); st.rerun()
        except Exception as e: st.warning(str(e))
    with tabs[3]:
        st.markdown('#### Rates')
        try: current=float(q('settings').eq('key','pay_play_rate').single().execute().data['value'])
        except: current=250.0
        rate=st.number_input('Pay & Play Rate per hour (₹)',min_value=0.0,value=current,step=10.0)
        coins=st.number_input('ACE Coins per ₹250 paid hour',min_value=0,value=50)
        if st.button('Save Rates'):
            db().table('settings').upsert({'key':'pay_play_rate','value':str(rate)}).execute(); db().table('settings').upsert({'key':'coins_per_250','value':str(coins)}).execute(); log_action('rates_updated',f'{rate}, coins {coins}'); st.success('Rates saved')
        st.markdown('#### Daily Collection Report')
        rd=st.date_input('Report Date',date.today(),key='report_date')
        try:
            ps=q('payments').gte('created_at',datetime.combine(rd,time.min).isoformat()).lt('created_at',datetime.combine(rd+timedelta(days=1),time.min).isoformat()).execute().data or []
            paid=[x for x in ps if x.get('payment_status')=='paid']
            st.metric('Confirmed Collection',money(sum(float(x.get('amount') or 0) for x in paid)))
            if ps: st.dataframe(pd.DataFrame(ps),use_container_width=True,hide_index=True)
        except Exception as e: st.warning(str(e))
    with tabs[4]:
        st.markdown('#### Refund Requests')
        try:
            refs=q('refund_requests').order('created_at',desc=True).limit(100).execute().data or []
            if refs:
                st.dataframe(pd.DataFrame(refs),use_container_width=True,hide_index=True)
                rid=st.selectbox('Refund ID',[x['id'] for x in refs]); rstatus=st.selectbox('Refund Status',['requested','approved','rejected','refunded'])
                if st.button('Update Refund'):
                    db().table('refund_requests').update({'status':rstatus,'updated_by':current_user()['id']}).eq('id',rid).execute(); log_action('refund_updated',f'{rid} {rstatus}'); st.success('Updated')
            else: st.info('कोई refund request नहीं।')
        except Exception as e: st.caption('Refund table setup होने पर यहाँ दिखेगा।')
        st.markdown('#### Waiting List')
        try:
            wl=q('waitlist').order('created_at',desc=True).limit(100).execute().data or []
            if wl: st.dataframe(pd.DataFrame(wl),use_container_width=True,hide_index=True)
            else: st.info('Waiting list खाली है।')
        except: pass
    with tabs[5]:
        try:
            logs=q('audit_logs').order('created_at',desc=True).limit(100).execute().data or []
            if logs: st.dataframe(pd.DataFrame(logs),use_container_width=True,hide_index=True)
            else: st.info('अभी कोई admin activity नहीं।')
        except Exception as e: st.warning(str(e))


def member_actions():
    st.subheader('Membership & Coins')
    u=current_user(); typ=u.get('account_type')
    if typ=='Monthly Membership':
        st.info('Monthly Membership: validity के दौरान रोज 1 घंटे का अधिकार। Reserved court Admin manage करेगा। Reception/Admin से daily court allot करवाएँ।')
    elif typ=='Court Membership':
        st.metric('Available Court Hours',u.get('court_hours_balance',0) or 0)
        st.caption('हर एक घंटे की confirmed court booking पर 1 hour deduct होगा। एक साथ दो courts बुक करने पर 2 hours deduct होंगे।')
        st.info('Custom package और special price Admin से प्राप्त करें।')
    else:
        st.metric('ACE Coins Balance',u.get('ace_coins',0) or 0)
        st.caption('हर ₹250 paid Pay & Play hour पर 50 ACE Coins। 250 Coins = 1 free court hour. Coins इस्तेमाल/adjustment Admin controls के तहत होगा।')


def main():
    client=db()
    if not client:
        logo_header(); st.warning('Supabase अभी connect नहीं है। नीचे दिए setup steps पूरे करें।')
        st.markdown('1. Supabase project बनाएँ।\n2. `supabase_setup.sql` को SQL Editor में पूरा Run करें।\n3. Streamlit Community Cloud → App → Settings → Secrets में `SUPABASE_URL` और `SUPABASE_ANON_KEY` डालें।\n4. Supabase Authentication में Email confirmations disable करें, क्योंकि इस app में email alias के जरिए Mobile/Member ID login है।\n5. पहला Admin Supabase Auth → Users में manually बनाएँ, फिर SQL Editor में `profiles` table पर उस user की `role` को `admin` करें।')
        st.code('SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"\nSUPABASE_ANON_KEY = "YOUR-ANON-PUBLIC-KEY"',language='toml')
        return
    if not current_user():
        # Mount/read the browser cookie component before attempting restore.
        cookie_manager()
        restored = restore_login_from_cookie()
        if restored is None:
            st.info('आपका Login Session जाँचा जा रहा है…')
            st.stop()
    if not current_user():
        login_screen(); return
    try:
        fresh=q('profiles').select('*').eq('id',current_user()['id']).single().execute().data
        st.session_state.user=fresh
        if not fresh.get('is_active',True): st.error('आपका account Admin ने inactive किया है।'); sign_out(); return
    except: pass
    with st.sidebar:
        st.image(str(APP_DIR/'assets'/'ace_logo.png'),width=125)
        st.markdown('## ACE Academy')
        st.write(current_user().get('full_name','Member'))
        st.caption(current_user().get('role','member'))
        if st.button('Logout',use_container_width=True): sign_out()
        if is_admin():
            page=st.radio('Menu',['Dashboard','Court Booking','Admin Controls'])
        else:
            page=st.radio('Menu',['My Dashboard','Book a Court','My Membership & Coins'])
    if is_admin():
        if page=='Dashboard': admin_dashboard()
        elif page=='Court Booking': booking_page(admin=True)
        else: admin_tools()
    else:
        if page=='My Dashboard': member_dashboard()
        elif page=='Book a Court': booking_page(admin=False)
        else: member_actions()

if __name__=='__main__': main()
