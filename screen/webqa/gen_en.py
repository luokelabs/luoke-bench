#!/usr/bin/env python3
"""Writes our own English web pages and the questions asked like VisualWebBench (sets/own_en.jsonl): 30 made-up
sites in six layouts (landing, news, shop, docs, forum, table), shot at 1280 x 1144 like the VisualWebBench pages, each
listing six items (three of them near misses) among the usual clutter; one web QA each; 20 of them also an element-OCR
question (a red box drawn round one block of text), the other 10 a heading-OCR question. Same tasks, prompts and scoring as the VisualWebBench part (`run_screen.py`, `vwb`), but
every page, name and number is invented and every domain is `.example`, so the pictures are ours to pass on.

    python3 -I screen/webqa/gen_en.py            # pages/en_*.html, and the boxes measured in Chromium -> sets/own_en.jsonl
    python3 -I screen/render.py screen/webqa/pages --only <the en_* names> --out ~/.cache/luoke-bench/screen/img

Needs Playwright with its Chromium (as render.py) to measure where the boxed block and the heading land.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")
W, H = 1280, 1144   # the size of the VisualWebBench screenshots
FONT = '-apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif'

# d: domain, b: brand, nav, h1, sub, cards: (title, body, meta), q/a: the web QA, box: card index for element OCR
# (None: this site gets the heading OCR question instead), c: accent colour
SITES = [
    dict(d="northfieldtrail.example", b="Northfield Trail Club", c="#2f6b3a", nav=["Trails", "Events", "Membership", "Shop"],
         h1="Autumn Ridge Walks 2026", sub="Guided walks every Saturday from 12 September to 28 November.",
         cards=[("Cedar Loop", "A gentle 6.4 km circuit through old cedar groves, suitable for families. Meet at the north car park at 8:30.", "Easy · 2 h"),
                ("Falcon Crest", "A steep 11.2 km climb to the Falcon Crest lookout with views over three valleys. Bring at least two litres of water.", "Hard · 5 h"),
                ("Mill Stream", "Follow the old mill stream for 8 km past four restored waterwheels and a small tea house.", "Moderate · 3 h")],
         q="Which walk on the page is the longest?", a=["Falcon Crest"], box=1),
    dict(d="larkspurbooks.example", b="Larkspur Books", c="#7a3b52", nav=["New", "Fiction", "Non-fiction", "Events"],
         h1="Staff Picks for Winter", sub="Twelve books our booksellers could not put down this season.",
         cards=[("The Salt Orchard", "Maren Holt's second novel follows three sisters who inherit a failing orchard on a windy island.", "£16.99"),
                ("Maps of Small Places", "Essays on village maps, parish boundaries and the people who drew them by hand.", "£12.50"),
                ("Night Ferry", "A quiet thriller set on the last ferry of the year, told in twelve hours.", "£9.99")],
         q="Who wrote The Salt Orchard?", a=["Maren Holt"], box=None),
    dict(d="brightkettle.example", b="BrightKettle", c="#c0582b", nav=["Kettles", "Toasters", "Spare parts", "Support"],
         h1="BrightKettle Pro 1.7 L", sub="Variable temperature kettle with keep-warm and a 360° base.",
         cards=[("Five set temperatures", "Choose 70, 80, 85, 90 or 100 °C for green tea, coffee or boiling water. The kettle keeps the water warm for up to 30 minutes.", "Feature"),
                ("Price", "Now £54.00, was £69.00. Free delivery on orders over £40.", "Offer"),
                ("Warranty", "Two-year warranty, extendable to five years when you register online within 30 days.", "Support")],
         q="What is the current price of the BrightKettle Pro?", a=["£54.00", "£54"], box=0),
    dict(d="harbourcinema.example", b="Harbour Cinema", c="#1d3557", nav=["Now showing", "Coming soon", "Membership", "Visit"],
         h1="This Week at the Harbour", sub="Screenings from Friday 4 December to Thursday 10 December.",
         cards=[("Paper Lanterns", "A drama about a lantern maker and her estranged son. Screen 2 at 18:15 and 20:40.", "PG · 112 min"),
                ("The Long Tide", "Documentary on the coastal villages that move inland every decade. Screen 1 at 19:00.", "U · 94 min"),
                ("Rocket Gran", "Family comedy. Screen 3 at 11:00 and 14:30 on Saturday and Sunday only. Children under 12 must come with an adult; booster seats are at the kiosk.", "U · 88 min")],
         q="What time is The Long Tide shown?", a=["19:00", "7 pm"], box=2),
    dict(d="moorlandweather.example", b="Moorland Weather", c="#2b6c8a", nav=["Today", "10-day", "Radar", "Warnings"],
         h1="Ashby Moor: 10-day Forecast", sub="Updated 06:00, Thursday 3 December.",
         cards=[("Thursday", "Light rain clearing by mid-afternoon. Highest 8 °C, lowest 3 °C, wind from the west at 25 km/h.", "Rain"),
                ("Friday", "Bright and cold with a sharp frost early. Highest 5 °C, lowest -2 °C.", "Sun"),
                ("Saturday", "Cloud thickening with snow likely on high ground after dark. Highest 3 °C.", "Snow")],
         q="What is the lowest temperature forecast for Friday?", a=["-2 °C", "-2", "minus 2"], box=None),
    dict(d="pinecrestclinic.example", b="Pinecrest Family Clinic", c="#3a7d7c", nav=["Doctors", "Book", "Vaccines", "Contact"],
         h1="Flu Vaccination Clinics", sub="Walk-in sessions for patients aged 18 and over.",
         cards=[("Where", "Room 4, ground floor. Use the side entrance on Willow Lane; the main door closes at 17:30.", "Location"),
                ("When", "Tuesdays and Thursdays 14:00 to 18:00 until 17 December. No appointment needed.", "Times"),
                ("Bring", "Your patient card or the six-digit number on your last letter from the clinic.", "Checklist")],
         q="On which days are the walk-in flu sessions for adults held?", a=["Tuesdays and Thursdays", "Tuesday and Thursday"], box=1),
    dict(d="quillandink.example", b="Quill & Ink Stationers", c="#5b4a8b", nav=["Pens", "Paper", "Notebooks", "Gifts"],
         h1="Fountain Pen Starter Sets", sub="Everything you need to begin, in one box.",
         cards=[("Wren Starter", "Steel nib in fine or medium, six cartridges and a converter. Available in sage, rust and navy.", "£28"),
                ("Heron Deluxe", "Gold-plated nib, a 50 ml bottle of blue-black ink and an A5 dot-grid notebook.", "£64"),
                ("Calligraphy Trio", "Three italic nibs of 1.1, 1.5 and 1.9 mm with a practice booklet.", "£35")],
         q="Which set includes a 50 ml bottle of ink?", a=["Heron Deluxe"], box=None),
    dict(d="riverbendrail.example", b="Riverbend Railway", c="#8a2c2c", nav=["Timetable", "Tickets", "Santa trains", "Volunteers"],
         h1="Santa Steam Specials", sub="Steam train rides with a visit from Santa, weekends in December.",
         cards=[("Departures", "Trains leave Riverbend station at 10:00, 12:00 and 14:00 and take 75 minutes return. Please arrive 20 minutes before departure to collect your tickets from the booking office.", "Timetable"),
                ("Fares", "Adults £18, children aged 2 to 15 £22 including a gift, under 2s free.", "Tickets"),
                ("Accessibility", "Carriage C has wheelchair spaces. Please tell us when booking so we can keep one free.", "Access")],
         q="How much is a child ticket?", a=["£22"], box=0),
    dict(d="saltmarshsurf.example", b="Saltmarsh Surf School", c="#127a8a", nav=["Lessons", "Hire", "Camps", "Conditions"],
         h1="Winter Surf Lessons", sub="Small groups, thick wetsuits, warm showers.",
         cards=[("Beginner", "Two-hour lesson with a 5 mm wetsuit, boots and gloves included. Maximum six people per coach.", "£45"),
                ("Improver", "For surfers who can stand up: turning, reading waves and paddling out through whitewater.", "£50"),
                ("Private", "One-to-one coaching at a time that suits the tide.", "£90")],
         q="What is the maximum group size for a beginner lesson?", a=["six", "6", "six people"], box=None),
    dict(d="copperpotcafe.example", b="The Copper Pot", c="#a0522d", nav=["Menu", "Book a table", "Gift cards", "Find us"],
         h1="Sunday Lunch Menu", sub="Served 12:00 to 16:00. Please book for groups of six or more.",
         cards=[("Roast of the day", "Slow-roasted beef or a nut roast with seasonal vegetables, Yorkshire pudding and gravy.", "£19.50"),
                ("Fish pie", "Smoked haddock, prawns and leeks under a cheddar mash crust, served with buttered greens. Allow 25 minutes, as each pie is baked to order.", "£17.00"),
                ("Sticky toffee pudding", "With vanilla ice cream or custard.", "£7.50")],
         q="Until what time is Sunday lunch served?", a=["16:00", "4 pm"], box=1),
    dict(d="ironbridgegym.example", b="Ironbridge Gym", c="#333a45", nav=["Classes", "Memberships", "Personal training", "Join"],
         h1="Class Timetable", sub="All classes are included in every membership.",
         cards=[("Spin 45", "Monday, Wednesday and Friday at 06:30 and 18:15 in Studio B. Arrive ten minutes early to set up your bike.", "45 min"),
                ("Strength Basics", "Tuesday and Thursday at 19:00. Learn the five main lifts with a coach.", "60 min"),
                ("Stretch & Breathe", "Sunday at 10:00 in Studio A.", "40 min")],
         q="In which studio are Spin 45 classes held?", a=["Studio B"], box=0),
    dict(d="hollowayhomes.example", b="Holloway Homes", c="#4a6fa5", nav=["Buy", "Rent", "Sell", "Valuations"],
         h1="3-bedroom house, Linden Road", sub="Offers in the region of £385,000.",
         cards=[("Key features", "Three bedrooms, two bathrooms, south-facing garden of 18 metres and off-road parking for two cars.", "Details"),
                ("Location", "Eight minutes' walk to Linden Road station and close to two primary schools.", "Area"),
                ("Viewings", "Open house on Saturday 12 December from 11:00 to 13:00.", "Viewings")],
         q="How long is the garden?", a=["18 metres", "18 m", "18 meters"], box=None),
    dict(d="starlingtech.example", b="Starling Tech Docs", c="#2563a6", nav=["Guides", "API", "Changelog", "Status"],
         h1="Rate Limits", sub="How many requests you can make and what happens when you go over.",
         cards=[("Default limits", "Each API key can make 600 requests per minute and 50,000 per day. Bursts above the per-minute limit return HTTP 429.", "Limits"),
                ("Retry-After", "When you are limited, wait the number of seconds in the Retry-After header before trying again.", "Errors"),
                ("Raising limits", "Teams on the Business plan can ask for up to 5,000 requests per minute.", "Plans")],
         q="By default, how many requests per day can one API key make?", a=["50,000", "50000"], box=0),
    dict(d="elmstreetvets.example", b="Elm Street Vets", c="#5f8a3a", nav=["Our team", "Pet health plan", "Emergencies", "Book"],
         h1="Pet Health Plan", sub="Spread the cost of routine care for your cat or dog.",
         cards=[("What's included", "Yearly vaccinations, flea and worm treatment, two health checks and 10% off other treatment.", "Cover"),
                ("Cost", "Cats £13 a month, dogs from £16 a month depending on size.", "Price"),
                ("Out of hours", "For emergencies after 19:00 call our partner hospital on 0100 555 0199.", "Emergency")],
         q="How much does the plan cost per month for cats?", a=["£13", "£13 a month"], box=None),
    dict(d="crestviewschool.example", b="Crestview Primary School", c="#2e5e4e", nav=["About", "Parents", "Term dates", "News"],
         h1="Term Dates 2026–27", sub="Please plan holidays around these dates.",
         cards=[("Autumn term", "Starts Wednesday 2 September, half term 26 to 30 October, ends Friday 18 December.", "Autumn"),
                ("Spring term", "Starts Monday 4 January, half term 15 to 19 February, ends Thursday 25 March.", "Spring"),
                ("Training days", "School is closed to pupils on 1 September and 4 January for staff training.", "INSET")],
         q="When does the autumn term end?", a=["Friday 18 December", "18 December"], box=1),
    dict(d="bluewrenair.example", b="Bluewren Air", c="#1c4e80", nav=["Book", "Manage", "Check in", "Flight status"],
         h1="Flight BW 418 Status", sub="Lindhaven to Port Arlo, Thursday 3 December.",
         cards=[("Departure", "Scheduled 09:40, now expected 10:25 from gate B14 because of the late arrival of the incoming aircraft. Boarding starts about 30 minutes before departure; keep checking the screens in the terminal.", "Delayed"),
                ("Arrival", "Expected 12:55 local time at Port Arlo terminal 2.", "Arrival"),
                ("Baggage", "Belt 6 after landing.", "Baggage")],
         q="From which gate does flight BW 418 depart?", a=["B14", "gate B14"], box=0),
    dict(d="maplegardencentre.example", b="Maple Garden Centre", c="#3f7f3f", nav=["Plants", "Tools", "Café", "Workshops"],
         h1="Winter Workshops", sub="Hands-on sessions in our glasshouse, tea and cake included.",
         cards=[("Wreath making", "Make a door wreath from fresh fir, holly and dried orange. All materials provided.", "6 Dec · £38"),
                ("Pruning roses", "Learn when and where to cut bush and climbing roses.", "13 Dec · £20"),
                ("Bulbs indoors", "Plant amaryllis and paperwhites to flower by January.", "20 Dec · £24")],
         q="How much does the wreath making workshop cost?", a=["£38"], box=None),
    dict(d="fernhillmuseum.example", b="Fernhill Museum", c="#6b4f2c", nav=["Exhibitions", "Visit", "Learning", "Support us"],
         h1="Clockmakers of the Valley", sub="Exhibition open until 28 February 2027 in the East Gallery.",
         cards=[("The exhibition", "More than 80 clocks made in valley workshops between 1780 and 1910, including the great astronomical clock from Fernhill church.", "About"),
                ("Tickets", "Adults £9, concessions £6, under 16s free. Free entry on the first Sunday of each month.", "Tickets"),
                ("Talks", "Curator talks on Wednesdays at 14:00.", "Events")],
         q="How many clocks are in the exhibition?", a=["More than 80", "80"], box=0),
    dict(d="sunnyvaleleisure.example", b="Sunnyvale Leisure Centre", c="#0f7ea8", nav=["Swimming", "Gym", "Courts", "Parties"],
         h1="Swimming Timetable", sub="Main pool 25 m, learner pool 12 m.",
         cards=[("Lane swimming", "Weekdays 06:30 to 09:00 and 12:00 to 13:30. Lanes are marked slow, medium and fast.", "Main pool"),
                ("Family swim", "Saturday and Sunday 10:00 to 12:00 with floats and inflatables.", "Main pool"),
                ("Lessons", "Children's lessons run Monday to Thursday from 16:00.", "Learner pool")],
         q="How long is the learner pool?", a=["12 m", "12 metres", "12 meters"], box=None),
    dict(d="openfieldfarm.example", b="Openfield Farm Shop", c="#8a6d1f", nav=["Shop", "Butcher", "Veg boxes", "Christmas"],
         h1="Christmas Orders", sub="Order by 15 December, collect 22 to 24 December.",
         cards=[("Free-range turkey", "Bronze turkeys from 4 kg to 9 kg, raised on our farm and dry-plucked by hand.", "£13.50/kg"),
                ("Veg box", "Potatoes, parsnips, carrots, sprouts and red cabbage for eight people.", "£22"),
                ("Collection", "Collect from the barn shop between 08:00 and 18:00; on 24 December we close at 14:00.", "Collection")],
         q="What is the last day to order for Christmas?", a=["15 December"], box=2),
    dict(d="tidewaterkayak.example", b="Tidewater Kayaks", c="#16697a", nav=["Tours", "Rentals", "Courses", "Safety"],
         h1="Sea Kayak Rentals", sub="Open daily 09:00 to 17:00 from April to October.",
         cards=[("Single kayak", "Two hours £30, half day £45, full day £65. Spray deck and buoyancy aid included. A dry bag and a waterproof phone case can be added for £5.", "Single"),
                ("Double kayak", "Two hours £48, half day £70.", "Double"),
                ("Before you go", "Everyone must watch the ten-minute safety talk and sign the trip sheet.", "Safety")],
         q="How much is a single kayak for a full day?", a=["£65"], box=0),
    dict(d="birchwoodlibrary.example", b="Birchwood Library", c="#4b5e7a", nav=["Catalogue", "Events", "Study rooms", "Join"],
         h1="Opening Hours", sub="Over the holidays some days are shorter.",
         cards=[("Normal week", "Monday to Friday 09:00 to 19:00, Saturday 10:00 to 16:00, closed Sunday.", "Hours"),
                ("Holidays", "Closed 25 and 26 December and 1 January. Open 10:00 to 14:00 on 24 and 31 December.", "Holidays"),
                ("Returns", "The returns box by the door is open all day, every day.", "Returns")],
         q="On which days is the library closed over the holidays?", a=["25 and 26 December and 1 January"], box=None),
    dict(d="parcelpath.example", b="ParcelPath", c="#d14b2a", nav=["Track", "Send", "Business", "Help"],
         h1="Track your parcel", sub="Tracking number PP 7741 0093 2210.",
         cards=[("Out for delivery", "Your parcel is on the van and should arrive today between 13:10 and 14:10. Driver: Tomas.", "Today"),
                ("Arrived at depot", "Lindhaven depot, 05:42.", "Yesterday"),
                ("Collected", "Collected from the sender, Holloway Print, at 16:20.", "Monday")],
         q="Between what times should the parcel arrive?", a=["13:10 and 14:10", "13:10 to 14:10"], box=0),
    dict(d="greenleafenergy.example", b="Greenleaf Energy", c="#2f8f46", nav=["Tariffs", "Account", "Smart meters", "Help"],
         h1="Fixed Green 24", sub="A 24-month fixed tariff with 100% renewable electricity.",
         cards=[("Unit rates", "Electricity 24.6p per kWh, standing charge 52.1p per day. Gas 6.1p per kWh, standing charge 31.4p per day. Both rates include VAT at 5%.", "Rates"),
                ("Exit fee", "£50 per fuel if you leave before the 24 months are up.", "Fees"),
                ("Payment", "Monthly direct debit only.", "Payment")],
         q="What is the electricity unit rate on Fixed Green 24?", a=["24.6p per kWh", "24.6p", "24.6 pence per kWh"], box=0),
    dict(d="castlecoveinn.example", b="Castle Cove Inn", c="#7d3c2a", nav=["Rooms", "Dining", "Offers", "Find us"],
         h1="Winter Break Offer", sub="Two nights with dinner on the first evening.",
         cards=[("Sea-view double", "Two nights for two people with breakfast both days and a three-course dinner, £298.", "Offer"),
                ("Dates", "Sunday to Thursday arrivals from 4 January to 26 March, except 14 February.", "When"),
                ("Dogs", "Well-behaved dogs welcome in garden rooms for £15 a night.", "Pets")],
         q="How much is the sea-view double offer?", a=["£298"], box=0),
    dict(d="rowanbikes.example", b="Rowan Bikes", c="#b03a2e", nav=["Bikes", "Servicing", "Hire", "Rides"],
         h1="Bike Servicing", sub="Book online and drop your bike off before 10:00.",
         cards=[("Safety check", "Brakes, gears, tyres and lights checked and adjusted while you wait, about 30 minutes.", "£25"),
                ("Full service", "Everything is stripped, cleaned and regreased. Ready the next working day.", "£95"),
                ("E-bike service", "Full service plus a motor and battery health report.", "£120")],
         q="Which service costs the most?", a=["E-bike service"], box=0),
    dict(d="thistlecouncil.example", b="Thistle District Council", c="#3d4f7d", nav=["Bins", "Council tax", "Parking", "Planning"],
         h1="Christmas Bin Collections", sub="Collections move by one or two days over the holidays.",
         cards=[("Week of 21 December", "Collections run as normal until Thursday 24 December.", "Normal"),
                ("Christmas Day", "Bins due on Friday 25 December will be collected on Monday 28 December instead. Please put them out by 07:00 and keep the lids closed.", "Changed"),
                ("Real trees", "Put your tree out by your green bin on 11 or 12 January; cut it into pieces under 1.5 m.", "Trees")],
         q="When will bins due on Christmas Day be collected?", a=["Monday 28 December", "28 December"], box=1),
    dict(d="hopscotchtoys.example", b="Hopscotch Toys", c="#d4632c", nav=["Ages 0–3", "Ages 4–7", "Ages 8+", "Sale"],
         h1="Wooden Marble Run", sub="Build towers, tracks and loops with 120 beech pieces.",
         cards=[("In the box", "120 pieces, 24 glass marbles and an idea book with 15 builds.", "Contents"),
                ("Age", "For children aged 4 and over. Contains small parts.", "Safety"),
                ("Price", "£42.00. Free gift wrap at checkout.", "Price")],
         q="How many glass marbles come in the box?", a=["24"], box=0),
    dict(d="nightjarradio.example", b="Nightjar Radio", c="#3a2f6b", nav=["Listen", "Schedule", "Podcasts", "About"],
         h1="Weekend Schedule", sub="All times local. Listen on 98.4 FM or online.",
         cards=[("Saturday 06:00", "Early Birds with Ruth Ama — birdsong, weather and gentle music to start the weekend. Send your dawn chorus recordings to the studio before Friday.", "3 h"),
                ("Saturday 14:00", "The Long Play — one album, start to finish, picked by a listener.", "2 h"),
                ("Sunday 21:00", "Night Shift — calm electronic music until midnight.", "3 h")],
         q="Who presents Early Birds?", a=["Ruth Ama"], box=0),
    dict(d="lantern-games.example", b="Lantern Games", c="#5d3a8e", nav=["Games", "News", "Support", "Store"],
         h1="Patch 2.4 Notes", sub="Released Thursday 3 December.",
         cards=[("New", "Added a winter map, Frostharbor, with ice that cracks when more than three players stand on it.", "Content"),
                ("Fixed", "Fixed a crash when changing language on the start screen.", "Fixes"),
                ("Balance", "Lantern bombs now deal 15% less damage.", "Balance")],
         q="What is the name of the new winter map?", a=["Frostharbor"], box=None),
]

# three more items per site (site number -> cards), shown after the first three: real pages list more than three things,
# and these are the near misses a reader has to look past (another walk, another price, another gate, another presenter)
MORE = {
    1: [("Beacon Hill", "A 9.8 km ridge walk to the old signal beacon, returning through Hatch Wood. Some short scrambles near the top.", "Moderate · 4 h"),
        ("Heron Lakes", "A flat 5.1 km path around the two lakes, good for birdwatching. Dogs on leads please.", "Easy · 1.5 h"),
        ("Quarry Edge", "A 10.6 km loop along the quarry rim with two steep descents. Not suitable in high wind.", "Hard · 4.5 h")],
    2: [("The Winter Orchard Year", "Gardener Tess Okafor's diary of pruning, grafting and storing apples through one cold season.", "£14.99"),
        ("A Harbour of Glass", "Ivo Marchetti's debut, about a glassblower's apprentice in a port town that is slowly sinking.", "£15.00"),
        ("Small Hours", "Poems by Ada Lindqvist, written on the night shift at a children's hospital.", "£10.99")],
    3: [("BrightKettle Mini 1.0 L", "Compact travel kettle with a single boil setting. Now £29.00, was £35.00.", "Related"),
        ("Limescale filter", "Replacement mesh filter for the Pro and the Mini. Pack of two, £6.50.", "Spare part"),
        ("Reviews", "Rated 4.6 out of 5 from 1,284 reviews. “Holds the temperature well” — verified buyer.", "4.6 ★")],
    4: [("Silver Coast", "Romantic drama restored in 4K. Screen 1 at 21:30 on Friday and Saturday only.", "12A · 104 min"),
        ("The Tide Clock", "Short films about the harbour made by local schools. Screen 3 at 17:00 on Sunday.", "U · 60 min"),
        ("Night of the Owls", "Animated adventure. Screen 2 at 10:30 and 13:00 daily.", "PG · 91 min")],
    5: [("Sunday", "Snow showers easing, then dry. Highest 2 °C, lowest -4 °C.", "Snow"),
        ("Monday", "Freezing fog slow to clear. Highest 1 °C, lowest -3 °C.", "Fog"),
        ("Tuesday", "Milder, with rain spreading from the west. Highest 7 °C, lowest 1 °C.", "Rain")],
    6: [("Children", "Nasal spray flu vaccines for children aged 2 to 17 are given by appointment on Wednesdays.", "Under 18s"),
        ("Covid boosters", "Booked sessions on Mondays 09:00 to 12:00 for patients aged 75 and over.", "Boosters"),
        ("Pharmacy", "Our pharmacy on the first floor is open Monday to Saturday 08:30 to 18:30.", "Pharmacy")],
    7: [("Kestrel Travel", "Short pocket pen with a fine steel nib and a 30 ml bottle of black ink in a tin case.", "£32"),
        ("Ink Sampler", "Ten 5 ml vials of our best-selling inks with a swatch card.", "£18"),
        ("Owl Classic", "Piston-filling pen with a medium nib and a cloth pen wrap.", "£48")],
    8: [("Family ticket", "Two adults and two children £70, including two gifts.", "Tickets"),
        ("Mince pie special", "Evening train at 18:00 with mulled wine, adults only, £26.", "Evening"),
        ("Parking", "Station car park £4 a day; free for blue badge holders.", "Visit")],
    9: [("Kids' club", "Saturday mornings for ages 8 to 14. Maximum eight children per coach, wetsuits included.", "£35"),
        ("Bodyboard taster", "One-hour session in the shallows, ideal for younger children.", "£25"),
        ("Board hire", "Soft-top boards £15 for two hours; wetsuit hire £10.", "Hire")],
    10: [("Mushroom Wellington", "Chestnut mushrooms and spinach in puff pastry with red wine gravy.", "£16.50"),
         ("Children's roast", "A smaller roast for under 12s, with ice cream to follow.", "£9.50"),
         ("Afternoon tea", "Served Monday to Saturday 15:00 to 17:30: sandwiches, scones and cakes.", "£18.00")],
    11: [("Spin 30", "Saturday at 09:00 in Studio C. A shorter ride for beginners.", "30 min"),
         ("Yoga Flow", "Wednesday at 12:15 in Studio A. Mats provided.", "50 min"),
         ("Boxfit", "Friday at 19:30 in Studio C. Gloves can be borrowed from reception.", "45 min")],
    12: [("Floor area", "1,140 sq ft over two floors; the kitchen is 5.2 metres by 3.8 metres.", "Size"),
         ("Council tax", "Band D. Energy rating C.", "Costs"),
         ("Similar homes", "2-bed flat, Linden Road, £245,000; 4-bed house, Ash Grove, with a 24-metre garden, £465,000.", "Nearby")],
    13: [("Upload limits", "Files can be up to 100 MB each, with at most 20,000 uploads per day for each project.", "Uploads"),
         ("Webhooks", "We send up to 50 webhook events per second and retry failed deliveries for 72 hours.", "Webhooks"),
         ("Sandbox keys", "Sandbox keys are limited to 60 requests per minute and 5,000 per day.", "Testing")],
    14: [("Rabbits", "Rabbits £9 a month, including myxomatosis and RHD vaccinations.", "Price"),
         ("Joining fee", "A one-off £20 joining fee, waived if you join before 31 January.", "Fees"),
         ("Opening hours", "Monday to Friday 08:00 to 19:00, Saturday 09:00 to 13:00.", "Hours")],
    15: [("Summer term", "Starts Monday 12 April, half term 31 May to 4 June, ends Wednesday 21 July.", "Summer"),
         ("Bank holidays", "School is closed on Monday 3 May.", "Closures"),
         ("Christmas concert", "Thursday 17 December at 14:00 in the main hall.", "Events")],
    16: [("Connection BW 652", "Port Arlo to Kestrel Bay leaves at 14:10 from gate C3; your connection is protected.", "Connecting"),
         ("Return BW 419", "Port Arlo to Lindhaven, Sunday 6 December, 17:35 from gate A9.", "Return"),
         ("Aircraft", "Airbus A320 with 174 seats. The seat map is in Manage booking.", "Aircraft")],
    17: [("Kokedama", "Wrap a fern in moss and string to make a hanging moss ball.", "10 Jan · £26"),
         ("Table centrepiece", "A candle centrepiece with ivy, pine cones and cinnamon.", "19 Dec · £34"),
         ("Kids' bird feeders", "Make a pine cone bird feeder; for ages 5 to 11 with an adult.", "21 Dec · £8")],
    18: [("Workshops", "Watch a restorer at work in the West Gallery on Saturdays; 12 clocks are taken apart each month.", "Events"),
         ("Café", "Open daily 10:00 to 16:30 in the old coach house.", "Visit"),
         ("Opening times", "Tuesday to Sunday 10:00 to 17:00; closed Mondays except bank holidays.", "Visit")],
    19: [("Aqua fit", "Tuesday and Thursday 19:00 to 19:45 in the main pool.", "Main pool"),
         ("Parent and toddler", "Weekdays 10:00 to 11:00, with the water warmed to 31 °C.", "Learner pool"),
         ("Diving", "Diving pit 4 m deep, open Saturday 14:00 to 16:00.", "Diving pit")],
    20: [("Gammon joint", "Smoked or unsmoked, from 2 kg to 4 kg, cured in our own smokehouse.", "£12.00/kg"),
         ("Mince pies", "Box of six, baked fresh every morning in December.", "£5.40"),
         ("Delivery", "Local delivery within 10 miles on 23 December only, £6.", "Delivery")],
    21: [("Stand-up paddleboard", "Two hours £25, half day £38, full day £55.", "SUP"),
         ("Guided sunset tour", "Two and a half hours with a guide, Fridays in June to August, £52 per person.", "Tours"),
         ("Weather", "We cancel rentals when the wind is over 15 knots and refund in full.", "Safety")],
    22: [("Study rooms", "Book up to two hours a day; rooms close 30 minutes before the library.", "Rooms"),
         ("Local history room", "Open Tuesday and Thursday 10:00 to 13:00.", "History"),
         ("Fines", "No fines on children's books. Adults 20p a day, up to £5 per item.", "Fines")],
    23: [("Label created", "Holloway Print created a label, 11:05.", "Monday"),
         ("Delivery options", "Choose a neighbour, a safe place or a ParcelPath locker before 12:00 today.", "Options"),
         ("Need help?", "Chat with us 08:00 to 20:00, or call 0100 555 0147.", "Help")],
    24: [("Compare: Flexible Saver", "Electricity 27.3p per kWh, standing charge 53.4p per day. No exit fee.", "Other tariff"),
         ("Compare: Fixed Green 12", "Electricity 25.9p per kWh, standing charge 52.1p per day.", "Other tariff"),
         ("Smart export", "We pay 15p for every kWh you export from solar panels.", "Export")],
    25: [("Garden double", "Two nights for two people with breakfast and dinner on the first evening, £258.", "Offer"),
         ("Tower suite", "Two nights with a four-poster bed and sea views from three windows, £388.", "Offer"),
         ("Spa add-on", "A 50-minute massage for £65 per person.", "Extras")],
    26: [("Puncture repair", "Tube replaced and tyre checked while you wait.", "£15"),
         ("Wheel true", "Spokes tensioned and the rim straightened, per wheel.", "£20"),
         ("Bike fit", "A 90-minute session to set saddle height, reach and cleats.", "£85")],
    27: [("New Year's Day", "Bins due on Friday 1 January will be collected on Saturday 2 January.", "Changed"),
         ("Recycling centre", "Closed 25 and 26 December and 1 January; open 09:00 to 16:00 on other days.", "Tips"),
         ("Garden waste", "No garden waste collections from 21 December to 8 January.", "Paused")],
    28: [("Expansion pack", "40 extra pieces and 12 glass marbles, including two spiral towers.", "£18.00"),
         ("Delivery", "Free delivery on orders over £50; next day £4.95.", "Delivery"),
         ("Reviews", "Rated 4.8 out of 5 from 312 reviews.", "Reviews")],
    29: [("Saturday 10:00", "Garden Line with Owen Pryce — your gardening questions answered live.", "2 h"),
         ("Sunday 07:00", "Early Hymns with Ruth Calder — choirs from around the region.", "2 h"),
         ("Sunday 12:00", "Kitchen Radio with Sam Ito — recipes and listeners' requests.", "2 h")],
    30: [("Maps", "Removed Ember Docks from ranked play while we rework the spawn points.", "Content"),
         ("Known issues", "Some players may see snow flicker on older graphics cards.", "Issues"),
         ("Store", "The Frost Lantern bundle is 20% off until 10 December.", "Store")],
}
for _n, _s in enumerate(SITES, 1):
    _s["cards"] = _s["cards"] + MORE[_n]


# the layout each site's page uses, by what kind of site it is (site number -> layout)
LAYOUT_OF = {**{n: "landing" for n in (1, 9, 12, 14, 17, 25)}, **{n: "news" for n in (2, 6, 15, 18, 27)},
             **{n: "shop" for n in (3, 7, 20, 28)}, **{n: "docs" for n in (13, 23, 24)},
             **{n: "forum" for n in (21, 26, 29, 30)}, **{n: "table" for n in (4, 5, 8, 10, 11, 16, 19, 22)}}


def cards_html(site, boxed, tag="div", cls="card", title_tag="h3"):
    out = []
    for i, (t, body, meta) in enumerate(site["cards"]):
        target = boxed and site.get("box") == i
        style = ' style="outline:3px solid #ff0000;outline-offset:4px"' if target else ""
        out.append(f'<{tag} class="{cls}"><div class="meta">{meta}</div><{title_tag}>{t}</{title_tag}>'
                   f'<p{" id=box" if target else ""}{style}>{body}</p></{tag}>')
    return "".join(out)


def footer(site):
    """A "more from" strip and the dense link footer most real sites end with (the footer fills the rest of the shot)."""
    cols = [(site["b"], site["nav"] + ["Opening times"]),
            ("About", ["About us", "Our history", "Careers", "Press office", "Contact us"]),
            ("Help", ["FAQs", "Accessibility", "Privacy notice", "Cookie settings", "Terms of use"]),
            ("Stay in touch", ["Newsletter", "Events calendar", "Blog", "Gift vouchers", "Sitemap"])]
    cs = "".join(f'<div><b>{h}</b>' + "".join(f"<div>{x}</div>" for x in xs) + "</div>" for h, xs in cols)
    tiles = "".join(f'<div class="tile"><div class="ph"></div><b>{n}</b><span>{x}</span></div>' for n, x in
                    zip(site["nav"], ["See what's new this month", "Popular with our regulars", "Answers to common questions",
                                      "Plan ahead for the new year"]))
    return (f'<section class="more"><h2>More from {site["b"]}</h2><div class="tiles">{tiles}</div></section>'
            f'<footer><div class="fcols">{cs}<div class="news"><b>Get the {site["b"]} newsletter</b>'
            f'<div>News and offers once a month. Unsubscribe at any time.</div><div class="inp">Your email address</div></div></div>'
            f'<div class="small">© 2026 {site["b"]} · www.{site["d"]} · Registered office: 12 Harbour Street, Lindhaven LN1 4AB · '
            f'Prices include VAT where applicable.</div></footer>')


def html(site, boxed, layout="landing"):
    """One page in one of six layouts. Real sites are busy, so every layout carries six items (three of them near
    misses), the usual clutter (cookie bar, promo strip, breadcrumbs, search, sidebars, ads) and a dense footer. The
    heading is #heading; the boxed block (element OCR) is #box, inside one of the site's first three items."""
    c, b, d = site["c"], site["b"], site["d"]
    nav = "".join(f'<a>{n}</a>' for n in site["nav"])
    cards = cards_html(site, boxed)
    head = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="shot" content="{W}x{H}">
<meta name="shot-full" content="no"><title>{b}</title><style>
body{{margin:0;font-family:{FONT};color:#1d1d1f;background:#f6f6f4;font-size:14px;min-height:100vh;display:flex;flex-direction:column}} a{{color:inherit}}
.more{{padding:6px 32px 0}} .more h2{{font-size:18px;margin:10px 0 8px}} .tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}}
.tile{{background:#fff;border:1px solid #e2e2e2;border-radius:6px;padding:8px;font-size:13px}} .tile b,.tile span{{display:block}} .tile span{{color:#666;font-size:12px}}
.tile .ph{{height:56px;background:#e9e9e6;border-radius:4px;margin-bottom:6px}}
.url{{background:#e7e7e4;color:#555;font-size:13px;padding:6px 24px}}
.meta{{font-size:11px;color:{c};font-weight:600;text-transform:uppercase;letter-spacing:.04em}}
.card p{{margin:0;line-height:1.45}} .muted{{color:#6b6b6b;font-size:12px}}
.cookie{{position:fixed;left:0;right:0;bottom:0;background:#222;color:#eee;font-size:13px;padding:10px 24px;display:flex;gap:16px;align-items:center}}
.cookie b{{background:{c};color:#fff;padding:5px 12px;border-radius:4px;font-weight:600}}
.promo{{background:#fff4d6;color:#6a4b00;font-size:13px;padding:6px 24px;text-align:center}}
.crumbs{{font-size:12px;color:#777;padding:8px 32px}}
.search{{border:1px solid #ccc;border-radius:16px;padding:5px 14px;color:#999;font-size:13px;background:#fff;min-width:180px}}
footer{{background:#2b2d31;color:#c9c9c9;font-size:12px;padding:18px 32px 60px;margin-top:18px;flex:1}}
.fcols{{display:grid;grid-template-columns:repeat(4,1fr) 1.4fr;gap:18px}} .fcols b{{color:#fff;display:block;margin-bottom:6px}} .fcols div div{{margin:3px 0}}
.news .inp{{background:#fff;color:#999;padding:6px 10px;border-radius:4px;margin-top:8px}}
.small{{border-top:1px solid #444;margin-top:14px;padding-top:10px;color:#999;font-size:11px}}
"""
    url = f'<div class="url">https://www.{d}/</div>'
    cookie = f'<div class="cookie">We use cookies to improve your experience on {b}. <b>Accept all</b><span>Settings</span></div>'
    foot = footer(site)
    h1, sub = site["h1"], site["sub"]
    if layout == "landing":
        return head + f"""header{{background:{c};color:#fff;display:flex;align-items:center;gap:32px;padding:16px 56px}}
header .brand{{font-weight:700;font-size:22px;margin-right:auto}} header a{{font-size:14px}}
.hero{{padding:30px 56px 14px}} h1{{font-size:40px;margin:0 0 8px}} .sub{{font-size:17px;color:#4a4a4a}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;padding:10px 56px 10px}}
.card{{background:#fff;border-radius:10px;padding:16px 20px;box-shadow:0 1px 3px rgba(0,0,0,.12)}} .card h3{{margin:4px 0 6px;font-size:18px}}
.band{{margin:14px 56px 0;background:#fff;border:1px solid #e2e2e2;border-radius:10px;padding:12px 20px;display:flex;gap:40px;font-size:13px;color:#444}}
</style></head><body>{url}<div class="promo">Winter opening hours apply from 21 December · Sign up to the {b} newsletter for updates</div>
<header><span class="brand">{b}</span>{nav}<span class="search">Search</span></header>
<section class="hero"><h1 id="heading">{h1}</h1><div class="sub">{sub}</div></section>
<section class="cards">{cards}</section>
<div class="band"><span>★ 4.7 from 2,310 reviews</span><span>Members save 10%</span><span>Questions? Chat with us 09:00–17:00</span><span>Gift vouchers from £10</span></div>
{foot}{cookie}</body></html>"""
    if layout == "news":
        return head + f"""header{{border-bottom:3px solid {c};padding:10px 32px;display:flex;align-items:center;gap:22px;background:#fff}}
header .brand{{font-family:Georgia,serif;font-weight:700;font-size:26px;margin-right:auto;color:{c}}} header a{{font-size:13px;text-transform:uppercase}}
.wrap{{display:grid;grid-template-columns:1fr 300px;gap:28px;padding:6px 32px}}
h1{{font-family:Georgia,serif;font-size:32px;margin:4px 0 6px;line-height:1.15}} .sub{{font-size:16px;color:#444;margin-bottom:8px}}
.card{{border-top:1px solid #ddd;padding:8px 0}} .card h3{{margin:2px 0 3px;font-size:16px;font-family:Georgia,serif}} .card p{{font-size:15px}}
aside .ad{{background:#eee;color:#999;height:250px;display:flex;align-items:center;justify-content:center;font-size:12px;margin-bottom:12px}}
aside li{{font-size:13px;margin:6px 0}} aside .box{{background:#fff;border:1px solid #ddd;padding:10px 12px;font-size:13px;margin-top:12px}}
</style></head><body>{url}<header><span class="brand">{b}</span>{nav}<span class="search">Search</span></header>
<div class="crumbs">Home › {site['nav'][0]} › {h1}</div>
<div class="wrap"><main><div class="muted">By the {b} desk · Updated 3 December 2026 · 4 min read · Share</div><h1 id="heading">{h1}</h1>
<div class="sub">{sub}</div>{cards}</main>
<aside><div class="ad">Advertisement</div><b>Most read</b><ol><li>Five things to know this week</li><li>Letters: your views</li><li>Weekend weather outlook</li><li>Your photos of the first frost</li><li>What's on in December</li></ol>
<div class="box"><b>Sign up for the morning briefing</b><div>The day's news in your inbox at 07:00.</div></div></aside></div>{foot}{cookie}</body></html>"""
    if layout == "shop":
        return head + f"""header{{background:#fff;display:flex;align-items:center;gap:20px;padding:12px 28px;border-bottom:1px solid #ddd}}
header .brand{{font-weight:800;font-size:22px;color:{c};margin-right:12px}} header a{{font-size:13px}} .cart{{margin-left:auto;font-size:13px}}
.wrap{{display:grid;grid-template-columns:200px 1fr;gap:22px;padding:8px 28px}}
.filters{{font-size:13px;color:#444}} .filters div{{margin:6px 0}} .filters b{{display:block;margin-top:12px}}
h1{{font-size:26px;margin:2px 0 4px}} .sub{{font-size:14px;color:#555;margin-bottom:10px}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.card{{background:#fff;border:1px solid #e3e3e3;border-radius:6px;padding:12px}} .card:before{{content:"";display:block;height:64px;background:#ececec;border-radius:4px;margin-bottom:8px}}
.card h3{{margin:4px 0 4px;font-size:15px}} .card p{{font-size:13px}}
.trust{{display:flex;gap:30px;font-size:12px;color:#555;margin-top:12px;border-top:1px solid #ddd;padding-top:10px}}
</style></head><body>{url}<div class="promo">Winter sale: up to 30% off selected lines · Ends Sunday</div>
<header><span class="brand">{b}</span>{nav}<span class="search">Search</span><span class="cart">Sign in · Basket (0)</span></header>
<div class="crumbs">Home › {site['nav'][0]}</div>
<div class="wrap"><div class="filters"><b>Sort by</b><div>Most popular ▾</div><b>Price</b><div>☐ Under £20</div><div>☐ £20–£50</div><div>☐ Over £50</div><b>Rating</b><div>☐ 4★ & up</div><div>☐ 3★ & up</div><b>Availability</b><div>☐ In stock</div><div>☐ Click & collect</div><b>Showing 6 of 6</b></div>
<main><h1 id="heading">{h1}</h1><div class="sub">{sub}</div><div class="cards">{cards}</div>
<div class="trust"><span>✓ Free returns within 30 days</span><span>✓ Secure checkout</span><span>✓ Rated 4.8 by 9,400 customers</span></div></main></div>{foot}{cookie}</body></html>"""
    if layout == "docs":
        toc = "".join(f'<div>{t}</div>' for t, _, _ in site["cards"])
        brand = b if b.endswith("Docs") else b + " Help"
        return head + f"""header{{background:#1f2328;color:#fff;display:flex;align-items:center;gap:24px;padding:10px 24px}}
header .brand{{font-weight:700;margin-right:auto}} header a{{font-size:13px;opacity:.85}}
.wrap{{display:grid;grid-template-columns:220px 1fr 180px;gap:26px;padding:12px 24px}}
nav.toc{{font-size:13px;border-right:1px solid #ddd;padding-right:12px}} nav.toc div{{margin:6px 0}} nav.toc b{{color:{c}}}
h1{{font-size:28px;margin:0 0 6px}} .sub{{font-size:15px;color:#444;margin-bottom:8px}}
.card{{margin:10px 0}} .card h3{{font-size:16px;margin:2px 0 3px}} .note{{background:#eef4ff;border-left:4px solid {c};padding:6px 10px;font-size:13px}}
.right{{font-size:12px;color:#555}} .right div{{margin:5px 0}} .fb{{margin-top:14px;font-size:13px;color:#555;border-top:1px solid #ddd;padding-top:8px}}
</style></head><body>{url}<header><span class="brand">{brand}</span>{nav}<span class="search">Search ⌘K</span></header>
<div class="wrap"><nav class="toc"><b>On this site</b><div>Getting started</div>{toc}<div>FAQ</div><div>Changelog</div><div>Contact support</div></nav>
<main><div class="crumbs" style="padding:0 0 6px">Home › {site['nav'][0]}</div><h1 id="heading">{h1}</h1><div class="sub">{sub}</div>
<div class="note">Last updated 28 November 2026. Something wrong on this page? Tell the {b} team.</div>{cards}
<div class="fb">Was this page helpful? Yes · No · ← Previous: Getting started · Next: FAQ →</div></main>
<div class="right"><b>On this page</b>{toc}</div></div>{foot}</body></html>"""
    if layout == "forum":
        cs = cards_html(site, boxed, cls="card post")
        return head + f"""header{{background:{c};color:#fff;display:flex;align-items:center;gap:20px;padding:10px 28px}}
header .brand{{font-weight:700;font-size:20px;margin-right:auto}} header a{{font-size:13px}}
.wrap{{display:grid;grid-template-columns:1fr 260px;gap:22px;padding:6px 28px}}
h1{{font-size:24px;margin:2px 0 3px}} .sub{{font-size:14px;color:#555;margin-bottom:8px}}
.post{{background:#fff;border:1px solid #ddd;border-radius:6px;padding:8px 14px;margin-bottom:8px;display:block}}
.post:before{{content:"● Posted by a member · 2 days ago · 14 replies";display:block;font-size:11px;color:#888;margin-bottom:3px}}
.post h3{{font-size:15px;margin:2px 0 3px}} .side{{font-size:13px;background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px 14px}}
.side li{{margin:4px 0}}
</style></head><body>{url}<header><span class="brand">{b} Community</span>{nav}<span class="search">Search threads</span></header>
<div class="crumbs">Forums › {site['nav'][0]} › Thread</div>
<div class="wrap"><main><h1 id="heading">{h1}</h1><div class="sub">{sub}</div>{cs}</main>
<div class="side"><b>Community rules</b><p>Be kind. No selling in threads. Report spam with the flag button.</p><b>Online now</b><p>312 members, 1,048 guests</p>
<b>Hot threads</b><ul><li>Introduce yourself here</li><li>Photos from the weekend</li><li>Lost and found</li><li>Ideas for next year</li></ul></div></div>{foot}{cookie}</body></html>"""
    # table
    rows = "".join(f"<tr><td>{meta}</td><td><b>{t}</b></td><td>"
                   + (f'<p id=box style="outline:3px solid #ff0000;outline-offset:4px">{body}</p>' if boxed and site.get("box") == i else f"<p>{body}</p>")
                   + "</td></tr>" for i, (t, body, meta) in enumerate(site["cards"]))
    return head + f"""header{{background:#fff;border-bottom:1px solid #ddd;display:flex;align-items:center;gap:22px;padding:10px 28px}}
header .brand{{font-weight:700;font-size:19px;color:{c};margin-right:auto}} header a{{font-size:13px}}
.bar{{background:{c};color:#fff;font-size:12px;padding:5px 28px}}
main{{padding:8px 28px}} h1{{font-size:26px;margin:4px 0 4px}} .sub{{font-size:14px;color:#555;margin-bottom:10px}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px}} td{{border:1px solid #ddd;padding:7px 10px;vertical-align:top}}
td:first-child{{width:140px;color:{c};font-size:12px;font-weight:600;text-transform:uppercase}} td:nth-child(2){{width:200px}} td p{{margin:0}}
.tabs{{display:flex;gap:18px;font-size:13px;border-bottom:1px solid #ddd;margin-bottom:8px}} .tabs span{{padding:6px 0}} .tabs .on{{border-bottom:2px solid {c};font-weight:600}}
.rel{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:12px}} .rel div{{background:#fff;border:1px solid #ddd;padding:10px;font-size:13px}}
</style></head><body>{url}<div class="bar">Service notice: online account pages will be unavailable 02:00–04:00 on Sunday.</div>
<header><span class="brand">{b}</span>{nav}<span class="search">Search</span></header>
<main><div class="crumbs" style="padding:0 0 4px">Home › {site['nav'][0]}</div><h1 id="heading">{h1}</h1><div class="sub">{sub}</div>
<div class="tabs"><span class="on">Overview</span><span>Details</span><span>Downloads</span><span>Contact</span></div>
<table>{rows}</table><p class="muted">Figures correct at the time of publishing. Download as PDF · Print this page</p>
<div class="rel"><div><b>Plan your visit</b><br>Getting here, parking and access</div><div><b>Sign up for updates</b><br>Changes sent to your inbox</div><div><b>Contact us</b><br>Phone lines open 09:00–17:00</div><div><b>Feedback</b><br>Tell us how we can improve</div></div></main>{foot}{cookie}</body></html>"""


def measure(paths_ids):
    """Normalized [x1, y1, x2, y2] of #box (or #heading) on each page, at the shot size."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": W, "height": H})
        page = ctx.new_page()
        for path, sel in paths_ids:
            page.goto("file://" + path)
            r = page.evaluate(f"(() => {{ const e = document.querySelector('{sel}'); const r = e.getBoundingClientRect();"
                              f" return [r.left - 7, r.top - 7, r.right + 7, r.bottom + 7]; }})()")
            out[path] = [round(r[0] / W, 3), round(r[1] / H, 3), round(r[2] / W, 3), round(r[3] / H, 3)]
        b.close()
    return out


def main():
    os.makedirs(PAGES, exist_ok=True)
    assert len(SITES) == 30 and sum(s["box"] is not None for s in SITES) == 20 and sorted(LAYOUT_OF) == list(range(1, 31))
    rows, measure_list = [], []
    for n, s in enumerate(SITES, 1):
        name = f"en{n:02d}"
        layout = LAYOUT_OF[n]
        open(os.path.join(PAGES, name + ".html"), "w", encoding="utf-8").write(html(s, False, layout))
        rows.append({"id": f"own_en_webqa_{n:02d}", "image": name + ".png", "task": "webqa", "q": s["q"], "answers": s["a"],
                     "website": s["d"]})
        if s["box"] is not None:
            bname = name + "_box"
            path = os.path.join(PAGES, bname + ".html")
            open(path, "w", encoding="utf-8").write(html(s, True, layout))
            rows.append({"id": f"own_en_element_ocr_{n:02d}", "image": bname + ".png", "task": "element_ocr",
                         "answers": [s["cards"][s["box"]][1]], "website": s["d"], "_measure": (path, "#box")})
        else:
            rows.append({"id": f"own_en_heading_ocr_{n:02d}", "image": name + ".png", "task": "heading_ocr",
                         "answers": [s["h1"]], "website": s["d"],
                         "_measure": (os.path.join(PAGES, name + ".html"), "#heading")})
    boxes = measure([r["_measure"] for r in rows if "_measure" in r])
    for r in rows:
        if "_measure" in r:
            r["bbox"] = boxes[r.pop("_measure")[0]]
    with open(os.path.join(HERE, "sets", "own_en.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), "questions ->", os.path.relpath(os.path.join(HERE, "sets", "own_en.jsonl")), file=sys.stderr)


if __name__ == "__main__":
    main()
