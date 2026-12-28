# Dogland 🐶

Ett mysigt spel där det bara finns hundar. Du har ett hus med sex rum (Sovrum, Lekrum,
Badrum, Kök, Vardagsrum och Trädgård). Dra in hundarna i huset och ta hand om dem:
klappa, mata, ge vatten, leka och låt dem sova. Spelet är gjort i Python med pygame-ce
och sparar automatiskt hur du lämnade huset.

Alla hundar är ritade av Juni (de visas precis som de är ritade) – hus, möbler, ljud och musik görs i kod, i mjuka pastellfärger (`pastel.py`).

## Installera (macOS/Linux)

Du behöver Python 3.9 eller nyare.

```bash
git clone https://github.com/cosmicotterpixel/dogland.git
cd dogland
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Köra

```bash
python main.py
```

(Första gången efter ett nytt skal: `source .venv/bin/activate` i mappen först.)

Hämta nyheter och nya hundar senare med `git pull`.

## Windows

1. Installera Python (3.9 eller nyare) från <https://www.python.org/downloads/windows/>.
   Kryssa i **Add python.exe to PATH** om installationen frågar.
2. Installera Git från <https://git-scm.com/download/win>.
3. Öppna **Kommandotolken** eller **PowerShell** och kör:

```bat
git clone https://github.com/cosmicotterpixel/dogland.git
cd dogland
py -m pip install -r requirements.txt
py main.py
```

Sedan räcker det att dubbelklicka på `run_windows.bat` i mappen (den installerar pygame-ce
om det saknas och startar spelet). Hämta nyheter med `git pull` i mappen.

- Säger Windows att `py` inte finns: prova `python` i stället för `py`.
- Går `pygame-ce` inte att installera på en helt ny Python-version: installera versionen före.
- Sparfilen ligger i `C:\Users\<ditt namn>\.dogland\save.json`.

## Kontroller (musen räcker!)

- **Dra en hund från listan till vänster** och släpp den i ett rum.
- **Dra hundar** mellan rummen. Släpp dem på listan för att ta bort dem ur huset.
  Släpp en hund på sängen så somnar den. Släpp den på det blå vattnet i badkaret så sitter den i vattnet (kroppen under ytan); lyfter du ut den droppar den vatten en stund.
- **Välj verktyg** längst ner (eller tryck `1`–`5`) och **klicka på en hund**:
  1. Klappa  2. Mata  3. Ge vatten  4. Leka  5. Sova (klicka igen för att väcka)
- Hundar i samma rum går ibland fram till varandra och pratar i pratbubblor ("Bark" och "Woof"), med ljuden `assets/sounds/woff1.wav` (Bark) och `woff2.wav` (Woof). De stör inte när du drar, badar, matar eller låter dem sova.
- En hund som varit ensam i sitt rum i en minut blir ensam och ledsen och visar en tankebubbla med en annan hund i (ledsen pose, eller ett regnmoln om hunden saknar ledsen bild). Kommer en annan hund till rummet blir den glad igen. Att klappa hjälper inte mot ensamhet.
- Ibland blir en hund smutsig (visar sin smutsiga bild). Ge den ett bad i badkaret så blir den ren.
- I sovrummet finns en garderob: hundar som har kläder går ibland dit och klär på sig.
- Håll musen över en hund för att se namn och hur mätarna mår
  (mat, vatten, glädje, energi). En pratbubbla visas när en hund är hungrig, törstig eller trött.
- `M` = ljud av/på, `F11` = helskärm, `Esc` = avsluta.

Spelet sparas automatiskt (var 15:e sekund och när du stänger) i `~/.dogland/save.json`.
Vill du börja om: ta bort den filen.

## Lägg till en ny hund (Junis sprites)

1. Lägg bildfilen i mappen `assets/dogs/` (PNG är bäst, men JPG/WEBP går också).
2. Starta spelet – hunden finns nu i listan till vänster. Inget annat behöver göras!

Så fungerar det:

- **Namnet** kommer från filnamnet: `Nisse.png` blir hunden *Nisse*, `Lilla_Sotis.png` blir *Lilla Sotis*.
- Bilden **skalas automatiskt** till lagom storlek och beskärs runt hunden.
- Har bilden **vit eller enfärgad bakgrund** tas den bort automatiskt (bara den som hänger
  ihop med bildens kant, så vita fläckar inne i hunden står kvar). Bilder som redan är
  genomskinliga lämnas som de är.
- **"Hållen"-pose** (t.ex. med armarna uppe när man lyfter hunden): lägg en extra bild vars namn
  innehåller `holding` (eller `hallen`, `hållen`, `lyft`), till exempel `Holding_Nisse.png`
  eller `Nisse_holding.png`. Den visas när man drar hunden. Saknas den används vanliga bilden.
  Är de två bilderna lika stora beskärs de likadant så att posen inte hoppar.
- **Ledsen pose**: lägg en bild vars namn innehåller `sad` (eller `ledsen`), t.ex. `Sad_Nisse.png` eller
  `Sad_Nisse.jpeg`. Den visas när hunden är ensam och ledsen (ensam i rummet i 60 sekunder). Har bilden vit/enfärgad bakgrund tas den bort
  som vanligt. Saknas den visas ett litet regnmoln över hunden i stället.
- **Smutsig bild**: lägg en bild vars namn innehåller `dirty` (eller `smutsig`), t.ex. `Dirty_Nisse.png`. Då och då
  (ovanligt, ungefär var 4:e–10:e minut) blir en hund med smutsig bild smutsig och visar den. Hunden blir ren igen när
  den badas (släpps på det blå vattnet i badkaret). Hundar utan smutsig bild blir aldrig smutsiga.
- **Kläder**: lägg en bild vars namn innehåller `clothing` (eller `kläder`, `clothes`, `outfit`), t.ex.
  `Clothing_Nisse.png`. Hundar med klädbild går då och då till garderoben i sovrummet, klär på sig och visar klädbilden
  i 5 minuter, sedan tar de av sig igen. Hundar utan klädbild använder inte garderoben.
- **Sovpose**: lägg en bild vars namn innehåller `sleeping` (eller `sleep`, `sover`), t.ex.
  `Sleeping_Nisse.png`. Rita hunden *stående* – spelet roterar den 90° så att hunden ligger ner när den
  sover (med huvudet mot kudden i sängen). Saknas den används vanliga bilden.
- Hundarna ska helst titta framåt eller lite åt höger; de speglas när de går åt andra hållet.
- Finns **inga** bilder i mappen visas två rosa-markerade PLATSHÅLLARE.

## Filer

- `focus.py` – låter fönstret komma fram och få fokus vid start (macOS)
- `main.py` – startar spelet (vsync på, farten är oberoende av skärmens bildhastighet)
- `game.py` – spelloop, mus, interaktioner, sparning
- `dogs.py` – inläsning av sprites + hundarnas beteende
- `house.py` – huset och rummen (ritas i kod)
- `ui.py`, `effects.py` – verktygsfält/hundlista, hjärtan och andra effekter
- `audio.py` – syntetiserad musik och ljud. Ät- och dricksljuden är `assets/sounds/crunch.wav` och `assets/sounds/drinking.wav` (byt ut filerna för andra ljud; saknas de används syntetiska ljud). Format: WAV/OGG, inte .caf
- `smoke_test.py` – snabbtest utan fönster: `python smoke_test.py`
- `tools/screenshots.py` – tar skärmdumpar utan fönster
