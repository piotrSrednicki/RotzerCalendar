# Polityka prywatności — projekt do uzupełnienia

> **Status: wersja robocza, nieopublikowana.** Ten dokument nie jest gotową
> polityką do Google Play ani poradą prawną. Nie publikuj go bez uzupełnienia
> danych administratora, sprawdzenia zachowania aplikacji i przeglądu prawnego.

## 1. Kto odpowiada za dane

Administratorem danych związanych z aplikacją jest:

- **Nazwa / imię i nazwisko:** `[uzupełnij przed publikacją]`
- **Adres kontaktowy:** `[uzupełnij przed publikacją]`
- **E-mail do spraw prywatności:** `[uzupełnij przed publikacją]`

Właściciel aplikacji i Google mogą pełnić różne role w odniesieniu do danych
użytkownika. Przed publikacją należy opisać te role zgodnie z rzeczywistą
konfiguracją usługi i obowiązującymi przepisami.

## 2. Jakie informacje przetwarza aplikacja

Aplikacja jest dziennikiem obserwacji cyklu. Użytkownik może zapisywać między
innymi:

- daty rozpoczęcia i zakończenia cykli oraz własne notatki;
- temperaturę, godzinę i miejsce pomiaru oraz oznaczenia zaburzeń pomiaru;
- krwawienie, obserwacje śluzu i szyjki macicy;
- informacje o bólu owulacyjnym, objawach piersiowych, współżyciu i testach LH;
- domyślną godzinę i miejsce pomiaru.

Te wpisy mogą ujawniać informacje o zdrowiu reprodukcyjnym i życiu intymnym.
Nie wpisuj do notatek danych, których nie chcesz przechowywać na swoim koncie
Google Drive.

Do logowania i dostępu do plików aplikacja korzysta z Google OAuth. W aktualnej
konfiguracji żąda zakresu `drive.file`, a nie pełnego dostępu do całego Dysku.
Token dostępu jest używany do komunikacji aplikacji z Google Drive. Szczegóły
dotyczące informacji o koncie dostępnych przez bibliotekę logowania oraz
przechowywania tokenów na urządzeniu trzeba potwierdzić dla finalnej wersji
aplikacji.

## 3. Dlaczego i gdzie informacje są używane

Wpisy i ustawienia służą do wyświetlania zapisanych obserwacji, wykresów,
porównań cykli oraz eksportów wybranych przez użytkownika. Aplikacja zapisuje
pliki JSON, ustawienia i utworzone eksporty w folderze aplikacji na osobistym
Dysku Google użytkownika.

Aplikacja nie ma lokalnej bazy danych ani własnego serwera aplikacyjnego do
przechowywania cykli. Podczas pracy dane są przetwarzane w pamięci aplikacji.
Właściwości pamięci podręcznej Flet, przechowywania tokenów, diagnostyki i
logowania trzeba sprawdzić na docelowej wersji Android przed stwierdzeniem,
jakie dane mogą pozostać lokalnie.

## 4. Udostępnianie

Aplikacja wysyła żądania do Google Drive w celu odczytu i zapisu plików
utworzonych przez aplikację. Google przetwarza dane zgodnie z własnymi warunkami
i polityką prywatności. Nie należy publikować twierdzenia, że Google jest
jedynym odbiorcą danych, dopóki nie zostaną sprawdzone biblioteki, usługi i
ustawienia używane w wydaniu.

W repozytorium nie skonfigurowano własnego serwera przechowującego wpisy ani
narzędzia analitycznego. Zachowanie zależności Flet, platformy Android i
sklepu aplikacji wymaga osobnego sprawdzenia przed publikacją.

## 5. Przechowywanie i usuwanie

Zapisane pliki pozostają na Dysku Google użytkownika, dopóki użytkownik ich nie
usunie z tego Dysku. Odinstalowanie aplikacji samo w sobie nie usuwa plików z
Dysku. Użytkownik może również cofnąć aplikacji dostęp w ustawieniach konta
Google; po cofnięciu dostępu aplikacja nie będzie mogła odczytywać ani zapisywać
tych plików.

Aktualna aplikacja loguje użytkownika przez Google i nie tworzy osobnego konta
RotzerCalendar. W ustawieniach można zażądać trwałego usunięcia plików
aplikacji: zapisanych cykli, ustawień i eksportów utworzonych przez
RotzerCalendar w jego folderze na Dysku Google. Aplikacja zachowuje inne pliki
o nierozpoznanych nazwach. Usunięcie danych nie usuwa konta Google ani nie cofa
zgody OAuth; użytkownik może cofnąć dostęp osobno w ustawieniach konta Google.
Operacja może nie zakończyć się w całości przy błędzie sieci lub uprawnień;
aplikacja informuje wtedy, że część plików mogła już zostać usunięta.

Przed wydaniem należy sprawdzić, czy finalny sposób logowania i model konta
podlegają wymaganiom Google Play dotyczącym usuwania kont; ta funkcja usuwa
dane aplikacji, ale nie jest usunięciem konta. Należy też zweryfikować
zachowanie usuwania na docelowym Androidzie i ustalić sposób obsługi próśb o
usunięcie danych oraz potwierdzenie zakresu usunięcia.

## 6. Bezpieczeństwo

Komunikacja z Google Drive odbywa się przez HTTPS i jest autoryzowana tokenem
OAuth. Dostęp do plików zależy również od zabezpieczeń konta Google użytkownika.
Nie umieszczaj sekretu OAuth w publicznym pakiecie Android. Nie można obiecać
braku ryzyka ani opisać jako potwierdzonych zabezpieczeń urządzenia lub
przechowywania tokenu, dopóki przepływ Android i jego biblioteki nie zostaną
zweryfikowane.

## 7. Prawa i kontakt

Użytkownik może zarządzać plikami zapisanymi na swoim Dysku Google, cofnąć
dostęp aplikacji i skontaktować się z administratorem w sprawie swoich praw.
Szczegółowy opis praw, terminów i sposobu składania wniosków musi zostać
uzupełniony przez administratora zgodnie z właściwymi przepisami:

- **Kontakt w sprawie danych:** `[uzupełnij przed publikacją]`
- **Organ nadzorczy i sposób złożenia skargi:** `[uzupełnij po przeglądzie prawnym]`

## 8. Zmiany polityki

Przed wydaniem administrator powinien określić, gdzie będzie publikowana
aktualna wersja polityki, jak użytkownicy będą informowani o istotnych zmianach
i jak będzie wskazywana data jej wejścia w życie.

## Lista przed publikacją — usuń tę sekcję z opublikowanej wersji

- Uzupełnij tożsamość administratora i kanał kontaktu; ustal role stron i
  podstawę prawną przetwarzania z doradcą prawnym.
- Sprawdź finalny przepływ OAuth, uprawnienia, dane profilu, przechowywanie i
  odświeżanie tokenów na Androidzie.
- Sprawdź Flet, zależności, logi, diagnostykę, analitykę, kopie zapasowe i
  zachowanie pamięci podręcznej na docelowym urządzeniu.
- Ustal proces realizacji próśb użytkowników, usuwania danych oraz procedurę
  incydentów i retencję ewentualnych danych technicznych.
- Sprawdź wymagania Google Play dotyczące usuwania kont w odniesieniu do
  finalnego modelu logowania; nie deklaruj usuwania konta, jeśli aplikacja go
  nie obsługuje.
- Porównaj politykę z formularzem Google Play Data safety, deklaracją zdrowotną,
  zakresem OAuth i zachowaniem wszystkich bibliotek w wydaniu.
- Opublikuj politykę pod stabilnym adresem HTTPS, dostępnym publicznie na całym
  świecie bez logowania jako zwykła strona WWW (nie PDF); dodaj link w aplikacji
  i w Google Play.
