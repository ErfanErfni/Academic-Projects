
import tkinter as tk
from tkinter import ttk, messagebox
import xml.etree.ElementTree as ET
import math
from pathlib import Path


# ==========================================
# 1. تنظیمات اولیه
# ==========================================

KML_FILE = Path(__file__).parent / "pharmacies.kml"

NAMESPACE = {
    "kml": "http://www.opengis.net/kml/2.2"
}

EARTH_RADIUS = 6371008.8

# نام هایی که نام اختصاصی داروخانه نیستند
GENERIC_NAMES = {
    "pharmacy",
    "drugstore",
    "داروخانه",
    "صيدليه",
    "صيدلية",
    "داروخانه شبانه روزی",
    "شبانه روزی"
}


# ==========================================
# 2. بررسی واقعی بودن نام
# ==========================================

def is_real_name(name):

    if not name:
        return False

    # یکسان سازی فاصله ها و نیم فاصله
    normalized = name.replace("\u200c", " ")
    normalized = " ".join(normalized.split()).casefold()

    if normalized in GENERIC_NAMES:
        return False

    return True


# ==========================================
# 3. استخراج اطلاعات داروخانه
# ==========================================

def get_pharmacy_name(place):

    fields = {}

    # خواندن SimpleData
    for field in place.findall(".//kml:SimpleData", NAMESPACE):

        key = field.get("name")
        value = field.text

        if key and value:
            fields[key] = value.strip()

    # خواندن Data
    for field in place.findall(".//kml:Data", NAMESPACE):

        key = field.get("name")
        value = field.findtext(
            "kml:value",
            namespaces=NAMESPACE
        )

        if key and value:
            fields[key] = value.strip()

    # اولویت با نام فارسی و نام اصلی
    candidates = [
        fields.get("name:fa"),
        fields.get("name"),
        place.findtext("kml:name", namespaces=NAMESPACE),
        fields.get("name:en")
    ]

    for name in candidates:

        if is_real_name(name):
            return name.strip()

    return "داروخانه بدون نام ثبت‌شده"


# ==========================================
# 4. استخراج شناسه OpenStreetMap
# ==========================================

def get_osm_id(place):

    fields = {}

    for field in place.findall(".//kml:SimpleData", NAMESPACE):

        key = field.get("name")
        value = field.text

        if key and value:
            fields[key] = value.strip()

    osm_id = fields.get("osm_id")

    if osm_id:
        return osm_id

    # استفاده از full_id در صورت نبود osm_id
    full_id = fields.get("full_id")

    if full_id:

        if full_id[0].lower() in ["n", "w", "r"]:
            return full_id[1:]

        return full_id

    return "ثبت نشده"


# ==========================================
# 5. خواندن داروخانه ها از فایل KML
# ==========================================

def load_pharmacies():

    tree = ET.parse(KML_FILE)
    root = tree.getroot()

    places = root.findall(
        ".//kml:Placemark",
        NAMESPACE
    )

    pharmacies = []

    for place in places:

        coordinates = place.findtext(
            ".//kml:Point/kml:coordinates",
            namespaces=NAMESPACE
        )

        if not coordinates:
            continue

        try:
            # ترتیب مختصات KML:
            # Longitude, Latitude, Altitude

            parts = coordinates.strip().split()[0].split(",")

            if len(parts) < 2:
                continue

            longitude = float(parts[0])
            latitude = float(parts[1])

            if not math.isfinite(latitude):
                continue

            if not math.isfinite(longitude):
                continue

            if not -90 <= latitude <= 90:
                continue

            if not -180 <= longitude <= 180:
                continue

        except (ValueError, IndexError):
            continue

        # استخراج اطلاعات
        name = get_pharmacy_name(place)
        osm_id = get_osm_id(place)

        pharmacies.append({
            "name": name,
            "osm_id": osm_id,
            "latitude": latitude,
            "longitude": longitude
        })

    return pharmacies


# ==========================================
# 6. محاسبه فاصله با فرمول Haversine
# ==========================================

def haversine(lat1, lon1, lat2, lon2):

    # تبدیل درجه به رادیان
    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    angle = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return EARTH_RADIUS * angle


# ==========================================
# 7. پیدا کردن نزدیک ترین داروخانه
# ==========================================

def find_nearest(pharmacies, user_lat, user_lon):

    if not pharmacies:
        return None, None

    nearest = None
    min_distance = float("inf")

    for pharmacy in pharmacies:

        distance = haversine(
            user_lat,
            user_lon,
            pharmacy["latitude"],
            pharmacy["longitude"]
        )

        if distance < min_distance:

            min_distance = distance
            nearest = pharmacy

    return nearest, min_distance


# ==========================================
# 8. تبدیل فاصله به متر و کیلومتر
# ==========================================

def format_distance(distance):

    if distance < 1000:
        return f"{distance:.1f} متر"

    return f"{distance / 1000:.2f} کیلومتر"


# ==========================================
# 9. کلاس اصلی برنامه
# ==========================================

class PharmacyFinderApp:

    def __init__(self, root, pharmacies):

        self.root = root
        self.pharmacies = pharmacies

        self.colors = {
            "background": "#F3F6FA",
            "navy": "#17324F",
            "teal": "#087F72",
            "teal_dark": "#06665C",
            "white": "#FFFFFF",
            "text": "#26384A",
            "muted": "#8291A3",
            "border": "#E0E7EF",
            "light_teal": "#E6F5F1",
            "light_blue": "#EAF0F7"
        }

        self.setup_window()
        self.setup_styles()
        self.create_widgets()

    # --------------------------------------
    # تنظیمات پنجره
    # --------------------------------------

    def setup_window(self):

        self.root.title("Nearest Pharmacy Finder")
        self.root.geometry("560x900")
        self.root.resizable(False, False)

        self.root.configure(
            bg=self.colors["background"]
        )

    # --------------------------------------
    # تنظیم ظاهر
    # --------------------------------------

    def setup_styles(self):

        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(
            "App.TEntry",
            font=("Segoe UI", 11),
            padding=10,
            fieldbackground=self.colors["white"],
            foreground=self.colors["text"],
            bordercolor=self.colors["border"]
        )

        style.configure(
            "Search.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=12,
            background=self.colors["teal"],
            foreground=self.colors["white"],
            borderwidth=0
        )

        style.map(
            "Search.TButton",
            background=[
                ("active", self.colors["teal_dark"]),
                ("pressed", self.colors["teal_dark"])
            ]
        )

        style.configure(
            "Clear.TButton",
            font=("Segoe UI", 10),
            padding=10,
            background=self.colors["light_blue"],
            foreground=self.colors["navy"],
            borderwidth=0
        )

    # --------------------------------------
    # سربرگ برنامه
    # --------------------------------------

    def create_header(self):

        header = tk.Frame(
            self.root,
            bg=self.colors["navy"],
            height=145
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Nearest Pharmacy Finder",
            font=("Segoe UI", 22, "bold"),
            bg=self.colors["navy"],
            fg=self.colors["white"]
        ).pack(pady=(21, 3))

        tk.Label(
            header,
            text="سامانه مکان یابی نزدیک ترین داروخانه",
            font=("Segoe UI", 11),
            bg=self.colors["navy"],
            fg="#D0DFEC"
        ).pack()

        tk.Label(
            header,
            text=f"{len(self.pharmacies)} داروخانه شناسایی شده",
            font=("Segoe UI", 9, "bold"),
            bg="#D8F3ED",
            fg=self.colors["teal"],
            padx=14,
            pady=5
        ).pack(pady=10)

    # --------------------------------------
    # کارت ورود مختصات
    # --------------------------------------

    def create_input_card(self, parent):

        card = tk.Frame(
            parent,
            bg=self.colors["white"],
            highlightbackground=self.colors["border"],
            highlightthickness=1
        )

        card.pack(fill="x")

        tk.Label(
            card,
            text="ورود مختصات نقطه موردنظر",
            font=("Segoe UI", 13, "bold"),
            bg=self.colors["white"],
            fg=self.colors["navy"]
        ).pack(
            anchor="w",
            padx=22,
            pady=(17, 3)
        )

        tk.Label(
            card,
            text="سیستم مختصات جغرافیایی WGS84",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 15)
        )

        tk.Label(
            card,
            text="Latitude  |  عرض جغرافیایی",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.latitude_entry = ttk.Entry(
            card,
            style="App.TEntry"
        )

        self.latitude_entry.pack(
            fill="x",
            padx=22,
            pady=(6, 15)
        )

        tk.Label(
            card,
            text="Longitude  |  طول جغرافیایی",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.longitude_entry = ttk.Entry(
            card,
            style="App.TEntry"
        )

        self.longitude_entry.pack(
            fill="x",
            padx=22,
            pady=(6, 20)
        )

    # --------------------------------------
    # دکمه های برنامه
    # --------------------------------------

    def create_buttons(self, parent):

        button_frame = tk.Frame(
            parent,
            bg=self.colors["background"]
        )

        button_frame.pack(
            fill="x",
            pady=16
        )

        ttk.Button(
            button_frame,
            text="جست وجوی نزدیک ترین داروخانه",
            style="Search.TButton",
            command=self.search_pharmacy
        ).pack(
            fill="x",
            pady=(0, 9)
        )

        ttk.Button(
            button_frame,
            text="پاک کردن اطلاعات",
            style="Clear.TButton",
            command=self.clear_form
        ).pack(fill="x")

    # --------------------------------------
    # کارت نتایج
    # --------------------------------------

    def create_result_card(self, parent):

        card = tk.Frame(
            parent,
            bg=self.colors["white"],
            highlightbackground=self.colors["border"],
            highlightthickness=1
        )

        card.pack(fill="x")

        tk.Label(
            card,
            text="نتیجه جست وجو",
            font=("Segoe UI", 13, "bold"),
            bg=self.colors["white"],
            fg=self.colors["navy"]
        ).pack(
            anchor="w",
            padx=22,
            pady=(16, 12)
        )

        # نام داروخانه
        tk.Label(
            card,
            text="نام نزدیک ترین داروخانه",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.name_result = tk.Label(
            card,
            text="هنوز جست وجویی انجام نشده است",
            font=("Segoe UI", 12, "bold"),
            bg=self.colors["white"],
            fg=self.colors["navy"],
            wraplength=460,
            justify="left"
        )

        self.name_result.pack(
            anchor="w",
            padx=22,
            pady=(4, 14)
        )

        # کارت فاصله
        distance_box = tk.Frame(
            card,
            bg=self.colors["light_teal"]
        )

        distance_box.pack(
            fill="x",
            padx=20,
            pady=(0, 15)
        )

        tk.Label(
            distance_box,
            text="فاصله مستقیم تا داروخانه",
            font=("Segoe UI", 9),
            bg=self.colors["light_teal"],
            fg=self.colors["teal"]
        ).pack(
            anchor="w",
            padx=15,
            pady=(10, 2)
        )

        self.distance_result = tk.Label(
            distance_box,
            text="-",
            font=("Segoe UI", 21, "bold"),
            bg=self.colors["light_teal"],
            fg=self.colors["teal"]
        )

        self.distance_result.pack(
            anchor="w",
            padx=15,
            pady=(0, 10)
        )

        # مختصات داروخانه
        tk.Label(
            card,
            text="مختصات نزدیک ترین داروخانه",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.coordinate_result = tk.Label(
            card,
            text="-",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        )

        self.coordinate_result.pack(
            anchor="w",
            padx=22,
            pady=(4, 12)
        )

        # شناسه OSM
        tk.Label(
            card,
            text="شناسه OpenStreetMap (OSM ID)",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.osm_id_result = tk.Label(
            card,
            text="-",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["white"],
            fg=self.colors["teal"]
        )

        self.osm_id_result.pack(
            anchor="w",
            padx=22,
            pady=(4, 12)
        )

        # مختصات کاربر
        tk.Label(
            card,
            text="مختصات ورودی کاربر",
            font=("Segoe UI", 9),
            bg=self.colors["white"],
            fg=self.colors["muted"]
        ).pack(
            anchor="w",
            padx=22
        )

        self.user_coordinate_result = tk.Label(
            card,
            text="-",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["white"],
            fg=self.colors["text"]
        )

        self.user_coordinate_result.pack(
            anchor="w",
            padx=22,
            pady=(4, 17)
        )

    # --------------------------------------
    # ساخت اجزای پنجره
    # --------------------------------------

    def create_widgets(self):

        self.create_header()

        main_frame = tk.Frame(
            self.root,
            bg=self.colors["background"]
        )

        main_frame.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=18
        )

        self.create_input_card(main_frame)
        self.create_buttons(main_frame)
        self.create_result_card(main_frame)

        tk.Label(
            main_frame,
            text="GIS Project  |  OpenStreetMap  |  Python",
            font=("Segoe UI", 8),
            bg=self.colors["background"],
            fg="#94A3B8"
        ).pack(pady=(12, 0))

        self.latitude_entry.focus_set()

        self.root.bind(
            "<Return>",
            lambda event: self.search_pharmacy()
        )

    # --------------------------------------
    # جست وجوی نزدیک ترین داروخانه
    # --------------------------------------

    def search_pharmacy(self):

        try:
            user_lat = float(
                self.latitude_entry.get().strip()
            )

            user_lon = float(
                self.longitude_entry.get().strip()
            )

            if not math.isfinite(user_lat) or not math.isfinite(user_lon):
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "خطای ورودی",
                "لطفاً عرض و طول جغرافیایی معتبر وارد کنید.",
                parent=self.root
            )

            return

        if not -90 <= user_lat <= 90:

            messagebox.showerror(
                "خطای مختصات",
                "عرض جغرافیایی باید بین 90- و 90 باشد.",
                parent=self.root
            )

            return

        if not -180 <= user_lon <= 180:

            messagebox.showerror(
                "خطای مختصات",
                "طول جغرافیایی باید بین 180- و 180 باشد.",
                parent=self.root
            )

            return

        nearest, distance = find_nearest(
            self.pharmacies,
            user_lat,
            user_lon
        )

        if nearest is None:

            messagebox.showerror(
                "خطا",
                "داروخانه معتبری پیدا نشد.",
                parent=self.root
            )

            return

        # نمایش نتیجه جست وجو
        self.name_result.config(
            text=nearest["name"]
        )

        self.distance_result.config(
            text=format_distance(distance)
        )

        self.coordinate_result.config(
            text=(
                f'{nearest["latitude"]:.6f} , '
                f'{nearest["longitude"]:.6f}'
            )
        )

        self.osm_id_result.config(
            text=nearest["osm_id"]
        )

        self.user_coordinate_result.config(
            text=f"{user_lat:.6f} , {user_lon:.6f}"
        )

        # چاپ نتایج در PyCharm
        print("\n========== نتیجه جست وجو ==========")

        print("نام داروخانه:", nearest["name"])
        print("OSM ID:", nearest["osm_id"])

        print(
            "مختصات داروخانه:",
            nearest["latitude"],
            nearest["longitude"]
        )

        print("مختصات کاربر:", user_lat, user_lon)
        print("فاصله:", round(distance, 2), "متر")

        print("====================================")

    # --------------------------------------
    # پاک کردن اطلاعات
    # --------------------------------------

    def clear_form(self):

        self.latitude_entry.delete(0, tk.END)
        self.longitude_entry.delete(0, tk.END)

        self.name_result.config(
            text="هنوز جست وجویی انجام نشده است"
        )

        self.distance_result.config(text="-")
        self.coordinate_result.config(text="-")
        self.osm_id_result.config(text="-")
        self.user_coordinate_result.config(text="-")


# ==========================================
# 10. اجرای برنامه
# ==========================================

def main():

    try:
        pharmacies = load_pharmacies()

    except (OSError, ET.ParseError, ValueError) as error:

        error_root = tk.Tk()
        error_root.withdraw()

        messagebox.showerror(
            "خطای فایل",
            f"امکان خواندن فایل KML وجود ندارد:\n{error}",
            parent=error_root
        )

        error_root.destroy()
        return

    if not pharmacies:

        error_root = tk.Tk()
        error_root.withdraw()

        messagebox.showerror(
            "خطا",
            "هیچ داروخانه معتبری در فایل KML پیدا نشد.",
            parent=error_root
        )

        error_root.destroy()
        return

    root = tk.Tk()

    PharmacyFinderApp(
        root,
        pharmacies
    )

    root.mainloop()


if __name__ == "__main__":
    main()
