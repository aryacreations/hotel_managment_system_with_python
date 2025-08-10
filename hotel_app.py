# hotel_app.py
import streamlit as st
import sqlite3
from datetime import date, datetime
import pandas as pd

# ----------------- CONFIG -----------------
DB_PATH = "hotel.db"
ROOM_CAPACITY = {"A": 5, "B": 5, "C": 5, "D": 5}  # how many rooms of each type exist
SERVICE_CHARGE = 1800

# ----------------- DB SETUP -----------------
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    address TEXT,
    id_proof TEXT,
    cindate TEXT,
    coutdate TEXT,
    room_type TEXT,
    room_no INTEGER,
    nights INTEGER,
    room_cost REAL,
    food_bill REAL,
    laundry_bill REAL,
    game_bill REAL,
    subtotal REAL,
    service_charge REAL,
    total_cost REAL,
    payment_status TEXT,
    created_at TEXT
)
''')
conn.commit()

# ----------------- STYLES -----------------
st.set_page_config(page_title="Luxury Hotel", layout="wide")
st.markdown(
    """
    <style>
    body { background-color: #f9f4ef; }

    /* Buttons */
    .stButton>button {
        background-color: #c97b41;
        color: white;
        border-radius: 10px;
        height: 42px;
        font-size: 15px;
        border: none;
        transition: all 0.2s ease-in-out;
    }
    .stButton>button:hover {
        background-color: #a65c2a;
        transform: scale(1.02);
    }

    .title {
        color:#5a381e;
        font-size:32px;
        font-weight:700;
        padding:6px;
        text-align:center;
    }

    /* Base section style */
    .section {
        padding:14px;
        border-radius:12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.06);
        margin-bottom:16px;
    }

    /* Specific section colors */
    .section-guest { background-color: #fff3e0; color: #4a2c15; }       /* Light orange */
    .section-food { background-color: #e0f7fa; color: #004d40; }       /* Light teal */
    .section-laundry { background-color: #ede7f6; color: #311b92; }    /* Light purple */
    .section-games { background-color: #f1f8e9; color: #33691e; }      /* Light green */
    .section-report { background-color: #fff8e1; color: #5d4037; }     /* Light cream */
    .section-settings { background-color: #e3f2fd; color: #0d47a1; }   /* Light blue */

    /* Muted small text */
    .small-muted { color: #6b6b6b; font-size:12px; }

    /* Table styling */
    table { width:100%; border-collapse: collapse; }
    th, td { padding: 6px; }
    th { background-color: #c97b41; color: white; }
    tr:nth-child(even) { background-color: #f5f5f5; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------- HELPERS -----------------
def calc_room_cost(room_type, nights):
    rates = {"A": 6000, "B": 5000, "C": 4000, "D": 3000}
    return rates.get(room_type, 0) * nights

def parse_date(d):
    if isinstance(d, str):
        return datetime.strptime(d, "%Y-%m-%d").date()
    return d

def dates_overlap(a_start, a_end, b_start, b_end):
    return not (a_end < b_start or b_end < a_start)

def available_room_number(room_type, cindate, coutdate):
    base = {"A": 100, "B": 200, "C": 300, "D": 400}
    cap = ROOM_CAPACITY[room_type]
    for i in range(1, cap + 1):
        candidate = base[room_type] + i
        c.execute("SELECT cindate, coutdate FROM bookings WHERE room_no = ?", (candidate,))
        rows = c.fetchall()
        conflict = False
        for (ci, co) in rows:
            if dates_overlap(parse_date(ci), parse_date(co), cindate, coutdate):
                conflict = True
                break
        if not conflict:
            return candidate
    return None

def count_active_bookings(room_type, cindate, coutdate):
    c.execute("SELECT cindate, coutdate FROM bookings WHERE room_type = ?", (room_type,))
    rows = c.fetchall()
    cnt = 0
    for (ci, co) in rows:
        if dates_overlap(parse_date(ci), parse_date(co), cindate, coutdate):
            cnt += 1
    return cnt

def save_booking_db(data):
    c.execute('''
        INSERT INTO bookings
        (name, address, id_proof, cindate, coutdate, room_type, room_no, nights, room_cost,
         food_bill, laundry_bill, game_bill, subtotal, service_charge, total_cost, payment_status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', data)
    conn.commit()
    return c.lastrowid

def fetch_all_bookings():
    c.execute("SELECT * FROM bookings ORDER BY created_at DESC")
    return c.fetchall()

def fetch_bookings_filtered(search_text=None):
    if not search_text:
        return fetch_all_bookings()
    q = f"%{search_text}%"
    c.execute("SELECT * FROM bookings WHERE name LIKE ? OR room_type LIKE ? OR room_no LIKE ? ORDER BY created_at DESC", (q,q,q))
    return c.fetchall()

def update_payment_status(booking_id, status):
    c.execute("UPDATE bookings SET payment_status = ? WHERE id = ?", (status, booking_id))
    conn.commit()

def get_total_revenue():
    c.execute("SELECT SUM(total_cost) FROM bookings WHERE payment_status='Paid'")
    val = c.fetchone()[0]
    return float(val or 0.0)

# ----------------- UI -----------------
st.markdown("<div class='title'>🏨 Hotel Management System </div>", unsafe_allow_html=True)
menu = ["New Booking", "View Bookings", "Daily Revenue Report", "Settings"]
choice = st.sidebar.radio("Menu", menu)

if choice == "New Booking":
    st.markdown('<div class="section section-guest"><h3>📅 Guest & Booking Details</h3></div>', unsafe_allow_html=True)
    with st.form("booking_form", clear_on_submit=False):
        col1, col2 = st.columns([2,1])
        with col1:
            name = st.text_input("Customer Name", key="name")
            address = st.text_area("Address", key="addr")
            id_proof = st.text_input("ID Proof (ID number or notes)", key="idproof")
        with col2:
            cindate = st.date_input("Check-in Date", value=date.today(), key="cindate")
            coutdate = st.date_input("Check-out Date", value=date.today(), key="coutdate")
            room_type = st.selectbox("Room Type", ["A","B","C","D"], index=0, key="rtype")
            nights = st.number_input("Nights Stayed", min_value=1, value=1, key="nights")

        st.markdown('<div class="section section-food"><h4>🍽 Room / Restaurant Orders</h4></div>', unsafe_allow_html=True)
        menu_items = {
            "Water (₹20)": 20,
            "Tea (₹10)": 10,
            "Breakfast Combo (₹90)": 90,
            "Lunch (₹110)": 110,
            "Dinner (₹150)": 150
        }
        food_cols = st.columns(len(menu_items))
        food_quantities = {}
        for (i, (label, price)) in enumerate(menu_items.items()):
            with food_cols[i]:
                qty = st.number_input(f"{label}", min_value=0, step=1, key=f"food_{i}")
                food_quantities[label] = qty

        st.markdown('<div class="section section-laundry"><h4>🧺 Laundry</h4></div>', unsafe_allow_html=True)
        laundry_items = {
            "Shorts (₹3)": 3,
            "Trousers (₹4)": 4,
            "Shirt (₹5)": 5,
            "Jeans (₹6)": 6,
            "Girlsuit (₹8)": 8
        }
        laundry_cols = st.columns(len(laundry_items))
        laundry_quantities = {}
        for (i, (label, price)) in enumerate(laundry_items.items()):
            with laundry_cols[i]:
                qty = st.number_input(f"{label}", min_value=0, step=1, key=f"laundry_{i}")
                laundry_quantities[label] = qty

        st.markdown('<div class="section section-games"><h4>🎮 Games / Activities (hrs)</h4></div>', unsafe_allow_html=True)
        game_items = {
            "Table Tennis (₹60/hr)": 60,
            "Bowling (₹80/hr)": 80,
            "Snooker (₹70/hr)": 70,
            "Video Games (₹90/hr)": 90,
            "Pool (₹50/hr)": 50
        }
        game_cols = st.columns(len(game_items))
        game_hours = {}
        for (i, (label, price)) in enumerate(game_items.items()):
            with game_cols[i]:
                hrs = st.number_input(f"{label}", min_value=0, step=1, key=f"game_{i}")
                game_hours[label] = hrs

        payment_status = st.selectbox("Payment Status", ["Pending", "Paid"], index=0)
        submitted = st.form_submit_button("💾 Save Booking")

        if submitted:
            if not name.strip():
                st.error("Please enter customer name.")
            elif coutdate < cindate:
                st.error("Check-out date must be after check-in date.")
            else:
                cind = parse_date(cindate)
                cout = parse_date(coutdate)
                overlapping = count_active_bookings(room_type, cind, cout)
                if overlapping >= ROOM_CAPACITY[room_type]:
                    st.error(f"No available rooms of type {room_type} for selected dates.")
                else:
                    room_no = available_room_number(room_type, cind, cout)
                    if room_no is None:
                        st.error("No individual room available.")
                    else:
                        room_cost = calc_room_cost(room_type, nights)
                        food_bill = sum(qty * price for (label, price), qty in zip(menu_items.items(), food_quantities.values()))
                        laundry_bill = sum(qty * price for (label, price), qty in zip(laundry_items.items(), laundry_quantities.values()))
                        game_bill = sum(hrs * price for (label, price), hrs in zip(game_items.items(), game_hours.values()))
                        subtotal = room_cost + food_bill + laundry_bill + game_bill
                        total_cost = subtotal + SERVICE_CHARGE
                        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        data = (
                            name.strip(), address.strip(), id_proof.strip(), str(cind), str(cout),
                            room_type, room_no, nights, room_cost, food_bill, laundry_bill, game_bill,
                            subtotal, SERVICE_CHARGE, total_cost, payment_status, created_at
                        )
                        booking_id = save_booking_db(data)
                        st.success(f"Booking saved! ID: {booking_id} — Room No: {room_no} — Total: ₹{total_cost:.2f}")

elif choice == "View Bookings":
    st.markdown('<div class="section section-report"><h3>📖 Bookings & Guest List</h3></div>', unsafe_allow_html=True)
    search = st.text_input("Search by name / room type / room no", "")
    data = fetch_bookings_filtered(search)
    if not data:
        st.info("No bookings found.")
    else:
        cols = ["id","name","address","id_proof","cindate","coutdate","room_type","room_no",
                "nights","room_cost","food_bill","laundry_bill","game_bill","subtotal","service_charge","total_cost","payment_status","created_at"]
        df = pd.DataFrame(data, columns=cols)
        df_display = df[["id","name","cindate","coutdate","room_type","room_no","nights","total_cost","payment_status","created_at"]]
        st.dataframe(df_display, use_container_width=True)
        sel_id = st.number_input("Enter Booking ID", min_value=1, step=1)
        if st.button("Load Booking Details"):
            sel = df[df["id"] == sel_id]
            if sel.empty:
                st.error("Booking ID not found.")
            else:
                row = sel.iloc[0]
                st.json(row.to_dict())
                new_status = st.selectbox("Update Payment Status", ["Pending", "Paid"], index=0 if row.payment_status=="Pending" else 1)
                if st.button("Update Payment Status"):
                    update_payment_status(sel_id, new_status)
                    st.success(f"Payment status updated to {new_status}")

elif choice == "Daily Revenue Report":
    st.markdown('<div class="section section-report"><h3>💰 Revenue & Summary</h3></div>', unsafe_allow_html=True)
    total_paid = get_total_revenue()
    st.metric("Total Paid Revenue (All Time)", f"₹{total_paid:,.2f}")
    today_str = date.today().strftime("%Y-%m-%d")
    c.execute("SELECT SUM(total_cost) FROM bookings WHERE payment_status='Paid' AND created_at LIKE ?", (f"{today_str}%",))
    today_paid = c.fetchone()[0] or 0
    st.metric("Today's Paid Revenue", f"₹{float(today_paid):,.2f}")
    c.execute("SELECT COUNT(*) FROM bookings WHERE date('now') BETWEEN cindate AND coutdate")
    active_rooms = c.fetchone()[0]
    st.metric("Rooms Occupied Today", active_rooms)

elif choice == "Settings":
    st.markdown('<div class="section section-settings"><h3>⚙️ Settings</h3></div>', unsafe_allow_html=True)
    colA,colB,colC,colD = st.columns(4)
    with colA:
        ra = st.number_input("Type A capacity", min_value=1, max_value=100, value=ROOM_CAPACITY["A"], key="capA")
    with colB:
        rb = st.number_input("Type B capacity", min_value=1, max_value=100, value=ROOM_CAPACITY["B"], key="capB")
    with colC:
        rc = st.number_input("Type C capacity", min_value=1, max_value=100, value=ROOM_CAPACITY["C"], key="capC")
    with colD:
        rd = st.number_input("Type D capacity", min_value=1, max_value=100, value=ROOM_CAPACITY["D"], key="capD")
    if st.button("Save capacities"):
        ROOM_CAPACITY["A"] = ra
        ROOM_CAPACITY["B"] = rb
        ROOM_CAPACITY["C"] = rc
        ROOM_CAPACITY["D"] = rd
        st.success("Capacities updated (for this session only). Modify code to make permanent.")
