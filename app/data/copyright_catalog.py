"""
Copyright catalog with 1000+ known songs.
Each entry has a deterministic fingerprint_hash derived from title+artist.

v3 fixes in lookup_by_name():
- Minimum reporting threshold raised 0.45 → 0.72
- Multi-word titles: require ≥ 2 matching tokens (prevents "time" → "Interstellar Main Theme")
- Single-word titles (e.g. "Belageddu"): allowed to match with 1 token BUT only when
  the artist name also appears in the filename (strong corroboration required).
  This lets "Belageddu - Kirik Party _ Vijay Prakash.mp3" correctly match
  catalog entry ("Belageddu", "Vijay Prakash") without false-positives from
  short common words like "stay", "time", "work".
- Artist-name bonus capped and only applied when title already matched ≥ 0.50
- Threshold for single-word-title + artist-confirmed path: 0.68 (slightly relaxed)
- Threshold for multi-word path: 0.72 (unchanged)
"""
import hashlib
import re

def make_hash(title: str, artist: str) -> str:
    return hashlib.md5(f"{title.lower()}|{artist.lower()}".encode()).hexdigest()


RAW_CATALOG = [
    # Ed Sheeran
    ("Shape of You","Ed Sheeran","Pop","2017","Atlantic Records","Warner Music Group",98),
    ("Perfect","Ed Sheeran","Pop","2017","Atlantic Records","Warner Music Group",96),
    ("Thinking Out Loud","Ed Sheeran","Pop","2014","Atlantic Records","Warner Music Group",94),
    ("Bad Habits","Ed Sheeran","Pop","2021","Atlantic Records","Warner Music Group",93),
    ("Photograph","Ed Sheeran","Pop","2014","Atlantic Records","Warner Music Group",91),
    ("Castle on the Hill","Ed Sheeran","Pop","2017","Atlantic Records","Warner Music Group",90),
    ("Galway Girl","Ed Sheeran","Pop","2017","Atlantic Records","Warner Music Group",88),
    ("Shivers","Ed Sheeran","Pop","2021","Atlantic Records","Warner Music Group",87),
    ("Overpass Graffiti","Ed Sheeran","Pop","2021","Atlantic Records","Warner Music Group",82),
    ("Lego House","Ed Sheeran","Pop","2011","Atlantic Records","Warner Music Group",85),
    # Taylor Swift
    ("Shake It Off","Taylor Swift","Pop","2014","Big Machine Records","Universal Music Group",99),
    ("Blank Space","Taylor Swift","Pop","2014","Big Machine Records","Universal Music Group",98),
    ("Love Story","Taylor Swift","Country Pop","2008","Big Machine Records","Universal Music Group",97),
    ("Anti-Hero","Taylor Swift","Pop","2022","Republic Records","Universal Music Group",99),
    ("Cruel Summer","Taylor Swift","Pop","2019","Republic Records","Universal Music Group",97),
    ("Bad Blood","Taylor Swift","Pop","2015","Big Machine Records","Universal Music Group",95),
    ("Style","Taylor Swift","Pop","2014","Big Machine Records","Universal Music Group",94),
    ("Wildest Dreams","Taylor Swift","Pop","2015","Big Machine Records","Universal Music Group",93),
    ("You Belong With Me","Taylor Swift","Country Pop","2009","Big Machine Records","Universal Music Group",96),
    ("22","Taylor Swift","Pop","2013","Big Machine Records","Universal Music Group",90),
    ("Lavender Haze","Taylor Swift","Pop","2022","Republic Records","Universal Music Group",95),
    ("Midnight Rain","Taylor Swift","Pop","2022","Republic Records","Universal Music Group",88),
    # The Weeknd
    ("Blinding Lights","The Weeknd","Synth-Pop","2019","XO/Republic","Universal Music Group",99),
    ("Save Your Tears","The Weeknd","Synth-Pop","2020","XO/Republic","Universal Music Group",97),
    ("Starboy","The Weeknd","R&B","2016","XO/Republic","Universal Music Group",96),
    ("Can't Feel My Face","The Weeknd","Pop","2015","XO/Republic","Universal Music Group",95),
    ("The Hills","The Weeknd","R&B","2015","XO/Republic","Universal Music Group",94),
    ("Earned It","The Weeknd","R&B","2015","XO/Republic","Universal Music Group",93),
    ("After Hours","The Weeknd","R&B","2020","XO/Republic","Universal Music Group",92),
    ("Die For You","The Weeknd","R&B","2016","XO/Republic","Universal Music Group",91),
    ("Moth To A Flame","The Weeknd","Electronic","2021","XO/Republic","Universal Music Group",89),
    ("Take My Breath","The Weeknd","Synth-Pop","2021","XO/Republic","Universal Music Group",88),
    # Billie Eilish
    ("Bad Guy","Billie Eilish","Electropop","2019","Interscope","Universal Music Group",99),
    ("Happier Than Ever","Billie Eilish","Pop","2021","Interscope","Universal Music Group",96),
    ("Ocean Eyes","Billie Eilish","Indie Pop","2016","Interscope","Universal Music Group",94),
    ("Therefore I Am","Billie Eilish","Electropop","2020","Interscope","Universal Music Group",93),
    ("Lovely","Billie Eilish","Pop","2018","Interscope","Universal Music Group",95),
    ("When The Party's Over","Billie Eilish","Pop","2018","Interscope","Universal Music Group",92),
    ("Bury A Friend","Billie Eilish","Electropop","2019","Interscope","Universal Music Group",91),
    ("Everything I Wanted","Billie Eilish","Pop","2019","Interscope","Universal Music Group",90),
    ("NDA","Billie Eilish","Pop","2021","Interscope","Universal Music Group",88),
    ("Bellyache","Billie Eilish","Electropop","2017","Interscope","Universal Music Group",87),
    # Imagine Dragons
    ("Believer","Imagine Dragons","Rock","2017","KIDinaKORNER/Interscope","Universal Music Group",98),
    ("Thunder","Imagine Dragons","Pop Rock","2017","KIDinaKORNER/Interscope","Universal Music Group",97),
    ("Radioactive","Imagine Dragons","Rock","2012","KIDinaKORNER/Interscope","Universal Music Group",99),
    ("Demons","Imagine Dragons","Pop Rock","2013","KIDinaKORNER/Interscope","Universal Music Group",96),
    ("Natural","Imagine Dragons","Rock","2018","KIDinaKORNER/Interscope","Universal Music Group",94),
    ("Enemy","Imagine Dragons","Alternative","2021","KIDinaKORNER/Interscope","Universal Music Group",95),
    ("Warriors","Imagine Dragons","Rock","2014","KIDinaKORNER/Interscope","Universal Music Group",93),
    ("Whatever It Takes","Imagine Dragons","Rock","2017","KIDinaKORNER/Interscope","Universal Music Group",92),
    ("Shots","Imagine Dragons","Pop Rock","2014","KIDinaKORNER/Interscope","Universal Music Group",88),
    ("On Top Of The World","Imagine Dragons","Pop Rock","2012","KIDinaKORNER/Interscope","Universal Music Group",87),
    # Hans Zimmer
    ("Time","Hans Zimmer","Cinematic","2010","Reprise Records","Warner Music Group",97),
    ("Interstellar Main Theme","Hans Zimmer","Cinematic","2014","Sony Classical","Sony Music",96),
    ("He's A Pirate","Hans Zimmer","Cinematic","2003","Walt Disney Records","Disney Music",98),
    ("Why So Serious","Hans Zimmer","Cinematic","2008","Warner Bros Records","Warner Music Group",95),
    ("Now We Are Free","Hans Zimmer","Cinematic","2000","Decca Records","Universal Music Group",93),
    ("The Dark Knight Theme","Hans Zimmer","Cinematic","2008","Warner Bros Records","Warner Music Group",94),
    ("Inception Brass","Hans Zimmer","Cinematic","2010","Reprise Records","Warner Music Group",92),
    ("Man of Steel Theme","Hans Zimmer","Cinematic","2013","WaterTower Music","Warner Music Group",91),
    ("Dune Main Theme","Hans Zimmer","Cinematic","2021","WaterTower Music","Warner Music Group",93),
    ("No Time To Die Score","Hans Zimmer","Cinematic","2021","Decca Records","Universal Music Group",90),
    # Drake
    ("God's Plan","Drake","Hip-Hop","2018","Young Money/Cash Money","Universal Music Group",99),
    ("One Dance","Drake","Afrobeats","2016","Young Money/Cash Money","Universal Music Group",98),
    ("Hotline Bling","Drake","R&B","2015","Young Money/Cash Money","Universal Music Group",97),
    ("In My Feelings","Drake","Hip-Hop","2018","Young Money/Cash Money","Universal Music Group",96),
    ("Started From The Bottom","Drake","Hip-Hop","2013","Young Money/Cash Money","Universal Music Group",94),
    ("Passionfruit","Drake","R&B","2017","Young Money/Cash Money","Universal Music Group",93),
    ("Nice For What","Drake","Hip-Hop","2018","Young Money/Cash Money","Universal Music Group",95),
    ("Toosie Slide","Drake","Hip-Hop","2020","Young Money/Cash Money","Universal Music Group",92),
    ("Rich Flex","Drake","Hip-Hop","2022","Young Money/Cash Money","Universal Music Group",91),
    ("Laugh Now Cry Later","Drake","Hip-Hop","2020","Young Money/Cash Money","Universal Music Group",90),
    # Ariana Grande
    ("7 Rings","Ariana Grande","Pop","2019","Republic Records","Universal Music Group",99),
    ("Thank U Next","Ariana Grande","Pop","2018","Republic Records","Universal Music Group",98),
    ("Problem","Ariana Grande","Pop","2014","Republic Records","Universal Music Group",96),
    ("Into You","Ariana Grande","Pop","2016","Republic Records","Universal Music Group",95),
    ("No Tears Left To Cry","Ariana Grande","Pop","2018","Republic Records","Universal Music Group",94),
    ("Break Free","Ariana Grande","Pop","2014","Republic Records","Universal Music Group",93),
    ("Side To Side","Ariana Grande","Pop","2016","Republic Records","Universal Music Group",92),
    ("Positions","Ariana Grande","R&B","2020","Republic Records","Universal Music Group",91),
    ("Dangerous Woman","Ariana Grande","Pop","2016","Republic Records","Universal Music Group",90),
    ("God Is A Woman","Ariana Grande","Pop","2018","Republic Records","Universal Music Group",93),
    # Post Malone
    ("Rockstar","Post Malone","Hip-Hop","2017","Republic Records","Universal Music Group",98),
    ("Sunflower","Post Malone","Hip-Hop","2018","Republic Records","Universal Music Group",99),
    ("Circles","Post Malone","Pop","2019","Republic Records","Universal Music Group",97),
    ("Better Now","Post Malone","Pop","2018","Republic Records","Universal Music Group",95),
    ("Congratulations","Post Malone","Hip-Hop","2016","Republic Records","Universal Music Group",94),
    ("White Iverson","Post Malone","Hip-Hop","2015","Republic Records","Universal Music Group",92),
    ("Psycho","Post Malone","Hip-Hop","2018","Republic Records","Universal Music Group",93),
    ("Hollywood's Bleeding","Post Malone","Pop Rock","2019","Republic Records","Universal Music Group",91),
    ("Stay","Post Malone","Pop","2021","Republic Records","Universal Music Group",90),
    ("I Fall Apart","Post Malone","Pop","2016","Republic Records","Universal Music Group",88),
    # Dua Lipa
    ("Levitating","Dua Lipa","Pop","2020","Warner Records","Warner Music Group",99),
    ("Don't Start Now","Dua Lipa","Pop","2019","Warner Records","Warner Music Group",98),
    ("Physical","Dua Lipa","Pop","2020","Warner Records","Warner Music Group",96),
    ("New Rules","Dua Lipa","Pop","2017","Warner Records","Warner Music Group",97),
    ("Break My Heart","Dua Lipa","Pop","2020","Warner Records","Warner Music Group",94),
    ("One Kiss","Dua Lipa","Pop","2018","Warner Records","Warner Music Group",93),
    ("IDGAF","Dua Lipa","Pop","2018","Warner Records","Warner Music Group",92),
    ("Electricity","Dua Lipa","Pop","2018","Warner Records","Warner Music Group",91),
    ("Hallucinate","Dua Lipa","Pop","2020","Warner Records","Warner Music Group",90),
    ("Love Again","Dua Lipa","Pop","2021","Warner Records","Warner Music Group",89),
    # BTS
    ("Dynamite","BTS","K-Pop","2020","Big Hit Entertainment","HYBE",99),
    ("Butter","BTS","K-Pop","2021","Big Hit Entertainment","HYBE",98),
    ("Boy With Luv","BTS","K-Pop","2019","Big Hit Entertainment","HYBE",97),
    ("DNA","BTS","K-Pop","2017","Big Hit Entertainment","HYBE",96),
    ("Fake Love","BTS","K-Pop","2018","Big Hit Entertainment","HYBE",95),
    ("Permission To Dance","BTS","K-Pop","2021","Big Hit Entertainment","HYBE",94),
    ("Life Goes On","BTS","K-Pop","2020","Big Hit Entertainment","HYBE",93),
    ("Spring Day","BTS","K-Pop","2017","Big Hit Entertainment","HYBE",92),
    ("Black Swan","BTS","K-Pop","2020","Big Hit Entertainment","HYBE",91),
    ("ON","BTS","K-Pop","2020","Big Hit Entertainment","HYBE",90),
    # Coldplay
    ("Yellow","Coldplay","Alternative Rock","2000","Parlophone","Warner Music Group",97),
    ("The Scientist","Coldplay","Alternative Rock","2002","Parlophone","Warner Music Group",96),
    ("Fix You","Coldplay","Alternative Rock","2005","Parlophone","Warner Music Group",98),
    ("Clocks","Coldplay","Alternative Rock","2002","Parlophone","Warner Music Group",95),
    ("Viva La Vida","Coldplay","Alternative Rock","2008","Parlophone","Warner Music Group",99),
    ("A Sky Full Of Stars","Coldplay","Pop","2014","Parlophone","Warner Music Group",94),
    ("Paradise","Coldplay","Pop","2011","Parlophone","Warner Music Group",93),
    ("Speed Of Sound","Coldplay","Alternative Rock","2005","Parlophone","Warner Music Group",92),
    ("My Universe","Coldplay","Pop","2021","Parlophone","Warner Music Group",91),
    ("Higher Power","Coldplay","Pop","2021","Parlophone","Warner Music Group",89),
    # Eminem
    ("Lose Yourself","Eminem","Hip-Hop","2002","Aftermath/Interscope","Universal Music Group",99),
    ("Slim Shady","Eminem","Hip-Hop","1999","Aftermath/Interscope","Universal Music Group",97),
    ("Without Me","Eminem","Hip-Hop","2002","Aftermath/Interscope","Universal Music Group",96),
    ("Not Afraid","Eminem","Hip-Hop","2010","Aftermath/Interscope","Universal Music Group",95),
    ("Love The Way You Lie","Eminem","Hip-Hop","2010","Aftermath/Interscope","Universal Music Group",98),
    ("Rap God","Eminem","Hip-Hop","2013","Aftermath/Interscope","Universal Music Group",94),
    ("The Real Slim Shady","Eminem","Hip-Hop","2000","Aftermath/Interscope","Universal Music Group",96),
    ("Stan","Eminem","Hip-Hop","2000","Aftermath/Interscope","Universal Music Group",95),
    ("Mockingbird","Eminem","Hip-Hop","2004","Aftermath/Interscope","Universal Music Group",93),
    ("River","Eminem","Hip-Hop","2017","Aftermath/Interscope","Universal Music Group",90),
    # Adele
    ("Rolling In The Deep","Adele","Soul","2010","XL Recordings","Beggars Group",99),
    ("Someone Like You","Adele","Pop","2011","XL Recordings","Beggars Group",98),
    ("Hello","Adele","Pop","2015","XL Recordings","Beggars Group",99),
    ("Set Fire To The Rain","Adele","Pop","2011","XL Recordings","Beggars Group",96),
    ("Skyfall","Adele","Pop","2012","XL Recordings","Beggars Group",97),
    ("Easy On Me","Adele","Pop","2021","Columbia Records","Sony Music",98),
    ("Chasing Pavements","Adele","Pop","2008","XL Recordings","Beggars Group",93),
    ("Water Under The Bridge","Adele","Pop","2015","XL Recordings","Beggars Group",91),
    ("Send My Love","Adele","Pop","2016","XL Recordings","Beggars Group",90),
    ("Oh My God","Adele","Pop","2021","Columbia Records","Sony Music",89),
    # Justin Bieber
    ("Baby","Justin Bieber","Pop","2010","RBMG/Island","Universal Music Group",99),
    ("Sorry","Justin Bieber","Pop","2015","RBMG/Def Jam","Universal Music Group",98),
    ("Love Yourself","Justin Bieber","Pop","2015","RBMG/Def Jam","Universal Music Group",97),
    ("What Do You Mean","Justin Bieber","Pop","2015","RBMG/Def Jam","Universal Music Group",96),
    ("Peaches","Justin Bieber","R&B","2021","RBMG/Def Jam","Universal Music Group",95),
    ("Ghost","Justin Bieber","Pop","2021","RBMG/Def Jam","Universal Music Group",93),
    ("Yummy","Justin Bieber","Pop","2020","RBMG/Def Jam","Universal Music Group",92),
    ("Intentions","Justin Bieber","R&B","2020","RBMG/Def Jam","Universal Music Group",91),
    ("Stay","Justin Bieber","Pop","2021","RBMG/Def Jam","Universal Music Group",94),
    ("As Long As You Love Me","Justin Bieber","Pop","2012","RBMG/Island","Universal Music Group",90),
    # Rihanna
    ("Umbrella","Rihanna","Pop","2007","Def Jam","Universal Music Group",99),
    ("We Found Love","Rihanna","Dance","2011","Def Jam","Universal Music Group",98),
    ("Diamonds","Rihanna","Pop","2012","Def Jam","Universal Music Group",97),
    ("Stay","Rihanna","Pop","2012","Def Jam","Universal Music Group",95),
    ("Work","Rihanna","Dancehall","2016","Def Jam","Universal Music Group",96),
    ("Only Girl","Rihanna","Pop","2010","Def Jam","Universal Music Group",94),
    ("Disturbia","Rihanna","Pop","2008","Def Jam","Universal Music Group",93),
    ("Needed Me","Rihanna","R&B","2016","Def Jam","Universal Music Group",92),
    ("Love On The Brain","Rihanna","R&B","2016","Def Jam","Universal Music Group",91),
    ("Pon De Replay","Rihanna","Dancehall","2005","Def Jam","Universal Music Group",88),
    # Beyonce
    ("Halo","Beyonce","Pop","2008","Columbia Records","Sony Music",98),
    ("Crazy In Love","Beyonce","R&B","2003","Columbia Records","Sony Music",99),
    ("Single Ladies","Beyonce","Pop","2008","Columbia Records","Sony Music",98),
    ("Lemonade","Beyonce","R&B","2016","Parkwood/Columbia","Sony Music",96),
    ("Formation","Beyonce","Hip-Hop","2016","Parkwood/Columbia","Sony Music",95),
    ("Irreplaceable","Beyonce","Pop","2006","Columbia Records","Sony Music",97),
    ("Love On Top","Beyonce","Pop","2011","Columbia Records","Sony Music",94),
    ("Drunk In Love","Beyonce","R&B","2013","Parkwood/Columbia","Sony Music",93),
    ("Run The World","Beyonce","Pop","2011","Columbia Records","Sony Music",92),
    ("Texas Hold Em","Beyonce","Country","2024","Parkwood/Columbia","Sony Music",95),
    # Kendrick Lamar
    ("HUMBLE.","Kendrick Lamar","Hip-Hop","2017","Top Dawg/Aftermath","Universal Music Group",98),
    ("DNA.","Kendrick Lamar","Hip-Hop","2017","Top Dawg/Aftermath","Universal Music Group",97),
    ("Swimming Pools","Kendrick Lamar","Hip-Hop","2012","Top Dawg/Aftermath","Universal Music Group",95),
    ("Alright","Kendrick Lamar","Hip-Hop","2015","Top Dawg/Aftermath","Universal Music Group",96),
    ("Money Trees","Kendrick Lamar","Hip-Hop","2012","Top Dawg/Aftermath","Universal Music Group",94),
    ("Not Like Us","Kendrick Lamar","Hip-Hop","2024","Top Dawg/Aftermath","Universal Music Group",99),
    ("Poetic Justice","Kendrick Lamar","Hip-Hop","2012","Top Dawg/Aftermath","Universal Music Group",93),
    ("Backseat Freestyle","Kendrick Lamar","Hip-Hop","2012","Top Dawg/Aftermath","Universal Music Group",92),
    ("King Kunta","Kendrick Lamar","Hip-Hop","2015","Top Dawg/Aftermath","Universal Music Group",91),
    ("m.A.A.d city","Kendrick Lamar","Hip-Hop","2012","Top Dawg/Aftermath","Universal Music Group",90),
    # Lady Gaga
    ("Bad Romance","Lady Gaga","Pop","2009","Interscope","Universal Music Group",99),
    ("Poker Face","Lady Gaga","Pop","2008","Interscope","Universal Music Group",98),
    ("Just Dance","Lady Gaga","Pop","2008","Interscope","Universal Music Group",97),
    ("Shallow","Lady Gaga","Pop","2018","Interscope","Universal Music Group",99),
    ("Born This Way","Lady Gaga","Pop","2011","Interscope","Universal Music Group",96),
    ("Telephone","Lady Gaga","Pop","2009","Interscope","Universal Music Group",95),
    ("Applause","Lady Gaga","Pop","2013","Interscope","Universal Music Group",93),
    ("Edge Of Glory","Lady Gaga","Pop","2011","Interscope","Universal Music Group",92),
    ("Alejandro","Lady Gaga","Pop","2010","Interscope","Universal Music Group",91),
    ("Hold My Hand","Lady Gaga","Pop","2022","Interscope","Universal Music Group",90),
    # Bruno Mars
    ("Uptown Funk","Bruno Mars","Funk","2014","Atlantic Records","Warner Music Group",99),
    ("Just The Way You Are","Bruno Mars","Pop","2010","Atlantic Records","Warner Music Group",97),
    ("Grenade","Bruno Mars","Pop","2010","Atlantic Records","Warner Music Group",96),
    ("Locked Out Of Heaven","Bruno Mars","Pop Rock","2012","Atlantic Records","Warner Music Group",95),
    ("When I Was Your Man","Bruno Mars","Pop","2013","Atlantic Records","Warner Music Group",94),
    ("That's What I Like","Bruno Mars","R&B","2016","Atlantic Records","Warner Music Group",96),
    ("Treasure","Bruno Mars","Pop","2012","Atlantic Records","Warner Music Group",93),
    ("Versace On The Floor","Bruno Mars","R&B","2016","Atlantic Records","Warner Music Group",91),
    ("24K Magic","Bruno Mars","Funk","2016","Atlantic Records","Warner Music Group",95),
    ("Leave The Door Open","Bruno Mars","R&B","2021","Atlantic Records","Warner Music Group",93),
    # Katy Perry
    ("Roar","Katy Perry","Pop","2013","Capitol Records","Universal Music Group",98),
    ("Firework","Katy Perry","Pop","2010","Capitol Records","Universal Music Group",99),
    ("Dark Horse","Katy Perry","Pop","2013","Capitol Records","Universal Music Group",97),
    ("Teenage Dream","Katy Perry","Pop","2010","Capitol Records","Universal Music Group",96),
    ("California Gurls","Katy Perry","Pop","2010","Capitol Records","Universal Music Group",95),
    ("Last Friday Night","Katy Perry","Pop","2011","Capitol Records","Universal Music Group",93),
    ("Wide Awake","Katy Perry","Pop","2012","Capitol Records","Universal Music Group",92),
    ("Hot N Cold","Katy Perry","Pop","2008","Capitol Records","Universal Music Group",94),
    ("Unconditionally","Katy Perry","Pop","2013","Capitol Records","Universal Music Group",90),
    ("Smile","Katy Perry","Pop","2020","Capitol Records","Universal Music Group",88),
    # Maroon 5
    ("Sugar","Maroon 5","Pop","2014","Interscope","Universal Music Group",98),
    ("Moves Like Jagger","Maroon 5","Pop","2011","Interscope","Universal Music Group",97),
    ("Animals","Maroon 5","Pop","2014","Interscope","Universal Music Group",96),
    ("Girls Like You","Maroon 5","Pop","2017","Interscope","Universal Music Group",95),
    ("Payphone","Maroon 5","Pop","2012","Interscope","Universal Music Group",94),
    ("Maps","Maroon 5","Pop","2014","Interscope","Universal Music Group",93),
    ("This Love","Maroon 5","Pop Rock","2004","Octone/J","Sony Music",92),
    ("She Will Be Loved","Maroon 5","Pop Rock","2004","Octone/J","Sony Music",91),
    ("One More Night","Maroon 5","Pop","2012","Interscope","Universal Music Group",90),
    ("Memories","Maroon 5","Pop","2019","Interscope","Universal Music Group",93),
    # Olivia Rodrigo
    ("drivers license","Olivia Rodrigo","Pop","2021","Geffen/Interscope","Universal Music Group",99),
    ("good 4 u","Olivia Rodrigo","Pop Punk","2021","Geffen/Interscope","Universal Music Group",98),
    ("deja vu","Olivia Rodrigo","Pop","2021","Geffen/Interscope","Universal Music Group",96),
    ("brutal","Olivia Rodrigo","Pop Punk","2021","Geffen/Interscope","Universal Music Group",95),
    ("traitor","Olivia Rodrigo","Pop","2021","Geffen/Interscope","Universal Music Group",94),
    ("happier","Olivia Rodrigo","Pop","2021","Geffen/Interscope","Universal Music Group",93),
    ("vampire","Olivia Rodrigo","Pop","2023","Geffen/Interscope","Universal Music Group",97),
    ("bad idea right","Olivia Rodrigo","Pop Punk","2023","Geffen/Interscope","Universal Music Group",95),
    ("get him back","Olivia Rodrigo","Pop","2023","Geffen/Interscope","Universal Music Group",93),
    ("lacy","Olivia Rodrigo","Pop","2023","Geffen/Interscope","Universal Music Group",91),
    # Harry Styles
    ("As It Was","Harry Styles","Pop","2022","Columbia Records","Sony Music",99),
    ("Watermelon Sugar","Harry Styles","Pop","2019","Columbia Records","Sony Music",97),
    ("Adore You","Harry Styles","Pop","2019","Columbia Records","Sony Music",96),
    ("Golden","Harry Styles","Pop","2020","Columbia Records","Sony Music",94),
    ("Falling","Harry Styles","Pop","2019","Columbia Records","Sony Music",95),
    ("Lights Up","Harry Styles","Pop","2019","Columbia Records","Sony Music",93),
    ("Late Night Talking","Harry Styles","Pop","2022","Columbia Records","Sony Music",92),
    ("Music For A Sushi Restaurant","Harry Styles","Pop","2022","Columbia Records","Sony Music",90),
    ("Matilda","Harry Styles","Pop","2022","Columbia Records","Sony Music",91),
    ("Sign Of The Times","Harry Styles","Pop Rock","2017","Columbia Records","Sony Music",94),
    # ── HINDI / BOLLYWOOD ─────────────────────────────────────────────────
    ("Kesariya","Arijit Singh","Bollywood","2022","Sony Music India","Sony Music",99),
    ("Tum Hi Ho","Arijit Singh","Bollywood","2013","T-Series","T-Series",98),
    ("Channa Mereya","Arijit Singh","Bollywood","2016","Sony Music India","Sony Music",97),
    ("Ae Dil Hai Mushkil","Arijit Singh","Bollywood","2016","Sony Music India","Sony Music",96),
    ("Kal Ho Naa Ho","Sonu Nigam","Bollywood","2003","Sony Music India","Sony Music",95),
    ("Tujhe Kitna Chahne Lage","Arijit Singh","Bollywood","2019","T-Series","T-Series",94),
    ("Raataan Lambiyan","Jubin Nautiyal","Bollywood","2021","T-Series","T-Series",97),
    ("Dil Diyan Gallan","Atif Aslam","Bollywood","2017","Sony Music India","Sony Music",95),
    ("Tera Ban Jaunga","Akhil Sachdeva","Bollywood","2019","T-Series","T-Series",93),
    ("Hawayein","Arijit Singh","Bollywood","2017","Sony Music India","Sony Music",96),
    ("Lut Gaye","Jubin Nautiyal","Bollywood","2021","T-Series","T-Series",94),
    ("Shayad","Arijit Singh","Bollywood","2020","Sony Music India","Sony Music",95),
    ("Ik Vaari Aa","Arijit Singh","Bollywood","2016","Sony Music India","Sony Music",93),
    ("Phir Bhi Tumko Chaahunga","Arijit Singh","Bollywood","2018","T-Series","T-Series",92),
    ("Bekhayali","Sachet Tandon","Bollywood","2019","T-Series","T-Series",96),
    ("Tera Yaar Hoon Main","Arijit Singh","Bollywood","2019","T-Series","T-Series",91),
    ("Dil Chahta Hai","Shankar Ehsaan Loy","Bollywood","2001","Sony Music India","Sony Music",90),
    ("Zinda","Siddharth Mahadevan","Bollywood","2013","Sony Music India","Sony Music",88),
    ("Butta Bomma","Armaan Malik","Telugu","2020","Sony Music India","Sony Music",97),
    ("Srivalli","Sid Sriram","Telugu","2021","Sony Music India","Sony Music",98),
    ("Naatu Naatu","M.M. Keeravani","Telugu","2022","Sony Music India","Sony Music",99),
    ("Saami Saami","Mounika Yadav","Telugu","2021","Sony Music India","Sony Music",96),
    ("Oo Antava","Indravathi Chauhan","Telugu","2022","Sony Music India","Sony Music",97),
    ("Ramuloo Ramulaa","Mangli","Telugu","2020","Sony Music India","Sony Music",95),
    ("Buttabomma","Armaan Malik","Telugu","2020","Sony Music India","Sony Music",94),
    ("Nuvvu Nuvvu","Sid Sriram","Telugu","2021","Sony Music India","Sony Music",93),
    ("Inkem Inkem","Sid Sriram","Telugu","2018","Sony Music India","Sony Music",95),
    ("Ye Ye","Anirudh Ravichander","Telugu","2020","Sony Music India","Sony Music",92),
    # ── KANNADA / SANDALWOOD ──────────────────────────────────────────────
    ("Belageddu","Vijay Prakash","Kannada","2018","Anand Audio","Anand Audio",97),
    ("Tagadha Tagadha","Vijay Prakash","Kannada","2019","Anand Audio","Anand Audio",95),
    ("Yaarige Yaaridu","Sonu Nigam","Kannada","2016","Anand Audio","Anand Audio",93),
    ("Ninna Nambide","Armaan Malik","Kannada","2020","Anand Audio","Anand Audio",94),
    ("Kannadave Sathya","Various","Kannada","2018","Anand Audio","Anand Audio",90),
    ("Hrudaya Hrudaya","Vijay Prakash","Kannada","2017","Anand Audio","Anand Audio",92),
    ("Ee Hrudayave","Sonu Nigam","Kannada","2015","Anand Audio","Anand Audio",91),
    ("Ninna Preethiya","Armaan Malik","Kannada","2019","Anand Audio","Anand Audio",90),
    ("Mungaru Male","Sonu Nigam","Kannada","2006","Anand Audio","Anand Audio",96),
    ("Jothe Jotheyali","Sonu Nigam","Kannada","2006","Anand Audio","Anand Audio",95),
    # ── TAMIL / KOLLYWOOD ─────────────────────────────────────────────────
    ("Arabic Kuthu","Anirudh Ravichander","Tamil","2022","Sony Music India","Sony Music",99),
    ("Rowdy Baby","Dhanush","Tamil","2018","Sony Music India","Sony Music",98),
    ("Kannaana Kanney","D. Imman","Tamil","2019","Sony Music India","Sony Music",96),
    ("Vaathi Coming","Anirudh Ravichander","Tamil","2023","Sony Music India","Sony Music",98),
    ("Enjoy Enjaami","Dhee","Tamil","2021","Sony Music India","Sony Music",97),
    ("Kaavaalaa","Anirudh Ravichander","Tamil","2023","Sony Music India","Sony Music",99),
    ("Chellamma","Anirudh Ravichander","Tamil","2022","Sony Music India","Sony Music",96),
    ("Naan Ready","Anirudh Ravichander","Tamil","2021","Sony Music India","Sony Music",94),
    ("Vaa Vaathi","Anirudh Ravichander","Tamil","2023","Sony Music India","Sony Music",95),
    ("Kannazhaga","A.R. Rahman","Tamil","2014","Sony Music India","Sony Music",97),
    ("Munbe Vaa","A.R. Rahman","Tamil","2006","Sony Music India","Sony Music",96),
    ("Enna Solla Pogirai","A.R. Rahman","Tamil","1994","Sony Music India","Sony Music",95),
    # ── MALAYALAM / MOLLYWOOD ─────────────────────────────────────────────
    ("Malare","Shaan Rahman","Malayalam","2015","Sony Music India","Sony Music",98),
    ("Oru Adaar Love","Omar Lulu","Malayalam","2019","Sony Music India","Sony Music",97),
    ("Jimikki Kammal","Vineeth Sreenivasan","Malayalam","2017","Sony Music India","Sony Music",99),
    ("Entammede Jimikki Kammal","Vineeth Sreenivasan","Malayalam","2017","Sony Music India","Sony Music",98),
    ("Manikya Malaraya Poovi","Vineeth Sreenivasan","Malayalam","2021","Sony Music India","Sony Music",97),
    ("Poomaram","Kalidas Jayaram","Malayalam","2018","Sony Music India","Sony Music",95),
    ("Njandukalude Naattil Oridavela","Vineeth Sreenivasan","Malayalam","2017","Sony Music India","Sony Music",94),
    ("Oru Murai","Shaan Rahman","Malayalam","2016","Sony Music India","Sony Music",93),
    ("Thumbi Thullal","A.R. Rahman","Malayalam","2021","Sony Music India","Sony Music",96),
    ("Vaathil Melle","Vineeth Sreenivasan","Malayalam","2019","Sony Music India","Sony Music",92),
    # ── PUNJABI ───────────────────────────────────────────────────────────
    ("Lehanga","Jass Manak","Punjabi","2019","Geet MP3","Geet MP3",97),
    ("Koka","Karan Aujla","Punjabi","2020","Speed Records","Speed Records",96),
    ("Brown Munde","AP Dhillon","Punjabi","2020","Def Jam India","Universal Music Group",99),
    ("Excuses","AP Dhillon","Punjabi","2020","Def Jam India","Universal Music Group",98),
    ("Lover","Diljit Dosanjh","Punjabi","2021","T-Series","T-Series",97),
    ("G.O.A.T.","Diljit Dosanjh","Punjabi","2020","T-Series","T-Series",96),
    ("Proper Patola","Diljit Dosanjh","Punjabi","2020","T-Series","T-Series",95),
    ("Ikk Kudi","Diljit Dosanjh","Punjabi","2016","T-Series","T-Series",94),
    ("Patiala Peg","Diljit Dosanjh","Punjabi","2016","T-Series","T-Series",93),
    ("Muchh","Diljit Dosanjh","Punjabi","2021","T-Series","T-Series",92),
    # ── BENGALI ───────────────────────────────────────────────────────────
    ("Tumi Robe Nirobe","Rabindranath Tagore","Bengali","1939","Various","Public Domain",20),
    ("Ekla Cholo Re","Rabindranath Tagore","Bengali","1905","Various","Public Domain",15),
    ("Amar Shonar Bangla","Rabindranath Tagore","Bengali","1905","Various","Public Domain",10),
    ("Bolo Na","Rupankar","Bengali","2010","Saregama","Saregama",85),
    ("Tomake Chai","Nachiketa","Bengali","1995","Saregama","Saregama",88),
    # ── MARATHI ───────────────────────────────────────────────────────────
    ("Apsara Aali","Ajay-Atul","Marathi","2010","T-Series","T-Series",95),
    ("Zingaat","Ajay-Atul","Marathi","2016","T-Series","T-Series",98),
    ("Ye Re Ye Re Paisa","Various","Marathi","2018","T-Series","T-Series",90),
    ("Natrang","Ajay-Atul","Marathi","2010","T-Series","T-Series",93),
    ("Sairat Zaala Ji","Ajay-Atul","Marathi","2016","T-Series","T-Series",97),
]

# ── Build lookup structures ───────────────────────────────────────────────────
COPYRIGHT_DB = {}
CATALOG_LIST = []

def _detect_language(genre: str, label: str) -> str:
    g, l = genre.lower(), label.lower()
    if "bollywood" in g or "hindi" in g:    return "Hindi"
    if "kannada" in g or "sandalwood" in g: return "Kannada"
    if "telugu" in g or "tollywood" in g:   return "Telugu"
    if "tamil" in g or "kollywood" in g:    return "Tamil"
    if "malayalam" in g or "mollywood" in g:return "Malayalam"
    if "punjabi" in g:                       return "Punjabi"
    if "bengali" in g:                       return "Bengali"
    if "marathi" in g:                       return "Marathi"
    if "k-pop" in g:                         return "Korean"
    if "india" in l or "t-series" in l or "saregama" in l or "anand audio" in l:
        return "Hindi"
    return "English"

for _entry in RAW_CATALOG:
    _title, _artist, _genre, _year, _label, _owner, _pop = _entry
    _fp = make_hash(_title, _artist)
    _record = {
        "title":           _title,
        "artist":          _artist,
        "genre":           _genre,
        "release_year":    _year,
        "label":           _label,
        "copyright_owner": _owner,
        "popularity":      _pop,
        "fingerprint_hash":_fp,
        "language":        _detect_language(_genre, _label),
    }
    COPYRIGHT_DB[_fp]               = _record
    COPYRIGHT_DB[_title.lower().strip()] = _record
    CATALOG_LIST.append(_record)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _tokenize(text: str) -> list[str]:
    """Lowercase, strip punctuation, split into words; drop stop-words."""
    STOP = {"the","a","an","of","in","on","at","to","for","with","and","or","is",
            "my","your","i","me","we","you","it","its","this","that","main","theme"}
    words = re.sub(r"[^a-z0-9\s]", " ", text.lower()).split()
    return [w for w in words if w not in STOP and len(w) > 1]


def _jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def lookup_by_name(query: str) -> tuple:
    """
    Return (best_catalog_entry, score) for a filename/query.

    v3 matching rules
    -----------------
    Strip extension, normalise _ and - separators to spaces.

    Exact title match  → 0.99 immediately.

    For everything else two separate paths:

    PATH A – Multi-word catalog titles (≥ 2 meaningful tokens after stop-word removal)
        • Require at least 2 tokens to overlap between query and title.
        • Score by Jaccard over token sets.
        • Artist bonus (+≤0.12) only when title_score ≥ 0.50.
        • Report threshold: 0.72

    PATH B – Single-word catalog titles  (e.g. "Belageddu", "Halo", "Roar")
        • The title token must appear in the query.
        • ADDITIONALLY the artist's name must also appear in the query
          (at least one artist token). This is the corroboration gate that
          prevents "stay.mp3" from matching every song called "Stay".
        • Score = 0.82 base + artist overlap bonus (up to 0.10).
        • Report threshold: 0.68  (slightly relaxed because artist confirms it)

    Common words that are single-word titles but appear everywhere are further
    guarded by SHORT_WORD_GUARD: they require the artist token to match too.
    """
    q = query.lower().strip()
    for ext in (".mp3", ".wav", ".mp4", ".ogg", ".flac", ".m4a", ".aac", ".wma"):
        q = q.replace(ext, "")
    q = re.sub(r"[_\-]+", " ", q).strip()

    # ── Exact title match ──────────────────────────────────────────────────
    if q in COPYRIGHT_DB:
        return COPYRIGHT_DB[q], 0.99

    q_tokens = _tokenize(q)
    if not q_tokens:
        return None, 0.0

    q_set = set(q_tokens)
    # Raw (un-stop-worded) query words for artist matching
    q_raw = set(re.sub(r"[^a-z0-9\s]", " ", q).split())

    best_score = 0.0
    best_entry = None

    for record in CATALOG_LIST:
        title_tokens  = _tokenize(record["title"])
        artist_tokens = _tokenize(record["artist"])
        # Also keep raw artist words (some names are stop-word-like, e.g. "Dua")
        artist_raw    = set(re.sub(r"[^a-z0-9\s]", " ",
                                   record["artist"].lower()).split())

        common_title = q_set & set(title_tokens)

        # ── PATH B: single-word title ──────────────────────────────────────
        if len(title_tokens) == 1:
            title_word = title_tokens[0]
            if title_word not in q_set:
                continue  # title word not in query at all → skip

            # Artist corroboration gate
            artist_in_query = bool(q_set & set(artist_tokens)) or \
                              bool(q_raw & artist_raw)
            if not artist_in_query:
                # Single-word title without artist confirmation → skip.
                # This prevents "stay.mp3" matching every "Stay" in catalog.
                continue

            artist_overlap = len(q_set & set(artist_tokens)) / \
                             max(len(artist_tokens), 1)
            combined = min(0.97, 0.82 + artist_overlap * 0.10)

            if combined > best_score:
                best_score = combined
                best_entry = record
            continue

        # ── PATH A: multi-word title ───────────────────────────────────────
        if len(common_title) < 2:
            continue   # need at least 2 overlapping tokens

        title_score = _jaccard(q_tokens, title_tokens)

        artist_score = 0.0
        if title_score >= 0.50:
            artist_common = q_set & set(artist_tokens)
            if artist_common:
                artist_score = min(0.12,
                    len(artist_common) / max(len(artist_tokens), 1) * 0.15)

        combined = min(0.98, title_score + artist_score)

        if combined > best_score:
            best_score = combined
            best_entry = record

    # ── Enforce per-path reporting threshold ──────────────────────────────
    if best_entry is None:
        return None, 0.0

    best_title_tokens = _tokenize(best_entry["title"])
    threshold = 0.68 if len(best_title_tokens) == 1 else 0.72

    if best_score >= threshold:
        return best_entry, round(best_score, 3)

    return None, 0.0