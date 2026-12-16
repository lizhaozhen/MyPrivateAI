"""Fictional merchants with the category a careful person would choose for each.

Names are invented so the statements never describe a real account. Categories use the
IDs from app/billing/transaction_categories.json.
"""

MERCHANTS: list[tuple[str, str, tuple[int, int]]] = [
    ("Harbourside Fresh Market", "groceries", (2500, 18000)),
    ("Greenleaf Supermarket", "groceries", (4000, 22000)),
    ("Hillcrest Butcher & Deli", "groceries", (1800, 9000)),
    ("Corner Grocer Northcote", "groceries", (900, 6000)),
    ("City Metro Transit Topup", "transport", (1000, 5000)),
    ("Southern Fuel Kew", "transport", (4500, 11000)),
    ("Bayline Tolls", "transport", (800, 4000)),
    ("Wilson St Parking", "transport", (600, 3500)),
    ("RideNow Trip", "transport", (1200, 6000)),
    ("Brightwater Energy", "utilities", (9000, 32000)),
    ("Riverlink Broadband", "utilities", (6900, 9900)),
    ("Coastal Water Services", "utilities", (5000, 15000)),
    ("Little Fins Swim School", "education", (2200, 9000)),
    ("Northside Music Lessons", "education", (4000, 12000)),
    ("Bright Minds Tutoring", "education", (5000, 15000)),
    ("Laneway Espresso Bar", "eating_out", (450, 2400)),
    ("Golden Dragon Restaurant", "eating_out", (3500, 16000)),
    ("Pizza Corner Takeaway", "eating_out", (1800, 5500)),
    ("QuickBite Delivery", "eating_out", (2000, 6500)),
    ("Wellcare Pharmacy", "health", (900, 8000)),
    ("Smile Dental Clinic", "health", (12000, 38000)),
    ("Parkview Medical Centre", "health", (4000, 9000)),
    ("Urban Threads Clothing", "shopping", (3000, 15000)),
    ("Circuit Electronics", "shopping", (5000, 60000)),
    ("Homeware Depot", "shopping", (1500, 12000)),
    ("Paper & Pen Stationers", "shopping", (800, 4000)),
    ("Stellar Streaming Sub", "others", (1099, 2299)),
    ("Lucky Paws Vet Supplies", "others", (2000, 9000)),
    ("PAYPAL *MK8812", "others", (1500, 7000)),
]

FOREIGN_MERCHANTS: list[tuple[str, str, str, float]] = [
    ("Skyward Airlines Online", "transport", "USD", 1.52),
    ("Pixel Game Store", "shopping", "USD", 1.52),
    ("Fjord Design Studio", "shopping", "EUR", 1.64),
    ("Sakura Hotel Booking", "others", "JPY", 0.0101),
]

FEES: list[tuple[str, str, int]] = [
    ("Annual Card Fee", "fee", 9900),
    ("Late Payment Fee", "fee", 1500),
    ("Foreign Transaction Fee", "fee", 0),
    ("Interest Charged on Purchases", "interest", 0),
]

PAYMENT_DESCRIPTIONS = ["Payment Received - Thank You", "BPAY Payment", "Direct Debit Payment"]
