"""The Baku board and its two card decks. Edit this file to make your own city."""

# Groups, from the seaside villages to the towers.
GROUPS = {
    "brown": 50, "sky": 50, "pink": 100, "orange": 100,
    "red": 150, "yellow": 150, "green": 200, "blue": 200,
}  # value = price of one house

START, JAIL, PARKING, GO_TO_JAIL = 0, 10, 20, 30
SALARY, BAIL, CASH = 200, 50, 1500


def street(name, group, price):
    return {"kind": "street", "name": name, "group": group, "price": price}


def station(name):
    return {"kind": "station", "name": name, "group": "station", "price": 200}


def utility(name):
    return {"kind": "utility", "name": name, "group": "utility", "price": 150}


def other(kind, name, amount=0):
    return {"kind": kind, "name": name, "amount": amount}


BOARD = [
    other("start", "Maaş günü"),
    street("Buzovna", "brown", 60),
    other("fund", "Papanın fondu"),
    street("Şüvəlan", "brown", 60),
    other("tax", "Vergi", 200),
    station("Şah İsmayıl Xətai"),
    street("Mərdəkan", "sky", 100),
    other("chance", "İmkan"),
    street("Kubinka", "sky", 100),
    street("Çapayev", "sky", 120),
    other("jail", "Həbsxana"),
    street("Baksovet", "pink", 140),
    utility("Azərişıq"),
    street("Altı moyka, üstü çayxana", "pink", 140),
    street("PlayStation klub", "pink", 160),
    station("28 May"),
    street("28 Mall", "orange", 180),
    other("fund", "Papanın fondu"),
    street("Gənclik Mall", "orange", 180),
    street("Targovaya", "orange", 200),
    other("parking", "AZPARKING"),
    street("Qız Qalası", "red", 220),
    other("chance", "İmkan"),
    street("Heydər Əliyev Mərkəzi", "red", 220),
    street("Səadət Sarayı", "red", 240),
    station("Sahil"),
    street("Amburan Beach Club", "yellow", 260),
    street("Sea Breeze", "yellow", 260),
    utility("Azərsu"),
    street("Marriott Boulevard", "yellow", 280),
    other("go_to_jail", "Həbsxanaya get"),
    street("Port Baku", "green", 300),
    street("Ağ Şəhər", "green", 300),
    other("fund", "Papanın fondu"),
    street("Bulvar", "green", 320),
    station("İçərişəhər"),
    other("chance", "İmkan"),
    street("Four Seasons", "blue", 350),
    other("tax", "Lüks alış-veriş", 100),
    street("Flame Towers", "blue", 400),
]


def rent(tile, houses, full_set):
    """Street rent. `houses` is 0-5, where 5 is a villa."""
    base = tile["price"] // 10
    if houses:
        return base * (5, 14, 30, 38, 46)[houses - 1]
    return base * (2 if full_set else 1)


# (text, effect). Effects:
#   ("cash", n)        take n from the bank (negative = pay)
#   ("each", n)        take n from every other player (negative = pay them)
#   ("repair", h, v)   pay h per house and v per villa
#   ("free",)          keep a get-out-of-jail card
#   ("go", tile)       move forward to a tile, collecting the salary on the way
#   ("jail",)          go straight to jail
CHANCE = [
    ("Təbriklər! TikTok-un kəşfətə düşdü, reklam çəkilişinə görə 150 manat götür.", ("cash", 150)),
    ("Yağışda taksi qiyməti kosmosa qalxdı. 50 manat ödə.", ("cash", -50)),
    ("Ən axırıncı telefonunun ekranı çatladı. 120 manat ödə.", ("cash", -120)),
    ("Influencer kimi ilk barterini bağladın. 100 manat götür.", ("cash", 100)),
    ("Süzməlidə hesab sənə girdi. 180 manat ödə.", ("cash", -180)),
    ("Bahalı duxu aldın ki, hamı dönüb baxsın. 90 manat ödə.", ("cash", -90)),
    ("Evə usta çağırdın, usta da evi sökdü. Hər evə 40, hər villaya 100 manat ödə.", ("repair", 40, 100)),
    ("Dayday kömək elədi. Növbəti dəfə həbsxanadan pulsuz çıxırsan.", ("free",)),
    ("Maaş günüdür! Birbaşa Maaş gününə keç.", ("go", 0)),
    ("Axşam Targovayaya çıx.", ("go", 19)),
    ("Həbsxanaya get.", ("jail",)),
]

FUND = [
    ("Ad günündə bomba padarka gəldi! Bankdan 200 manat götür.", ("cash", 200)),
    ("Toydan yaxşı nəmər çıxdı, maşallah! Hər oyunçudan 100 manat al.", ("each", 100)),
    ("Qohum “sən mənliksən” deyib pul atdı. Bankdan 200 manat al.", ("cash", 200)),
    ("Taksit kartdan “sürpriz” borc çıxdı. 150 manat ödə.", ("cash", -150)),
    ("Köhnə dostunun vicdanı ayıldı, borcu qaytardı. 100 manat al.", ("cash", 100)),
    ("Özünə əl gəzdirdin, salon full paket. 70 manat ödə.", ("cash", -70)),
    ("Maman “cibində olsun” deyə gəzməyə pul verdi. 150 manat götür.", ("cash", 150)),
    ("Dostunun ad gününə məcbur zərf qoydun. 50 manat ödə.", ("cash", -50)),
    ("Ailəvi tanış köməyə çatdı. Bankdan 150 manat götür.", ("cash", 150)),
]
