- Przygotować materiały o metodzie Rötzera jako późniejsze źródła dla chatbota
  AI; zablokowane do czasu dostarczenia źródłowego dokumentu i przeglądu przez
  odpowiedniego eksperta.
- [x] Dodać krótki samouczek w aplikacji: rozpoczęcie cyklu, codzienne wpisy,
  historia, porównanie cykli i eksport.
- [x] Umożliwić wybór dowolnego dnia widocznego cyklu z poziomu wykresu w celu
  dodania lub edycji obserwacji.
- [x] Pokazać długość zakończonych cykli i ostatnie statystyki długości oraz
  wyjaśnić braki danych w porównaniach.
- [x] Wyświetlić zapisane obserwacje w przewijanych kolumnach według dnia cyklu,
  bez wyliczania ani interpretowania płodności.
- [x] Pokazać folder aplikacji na Dysku Google i rzeczywisty czas ostatniego
  udanego odczytu/zapisu w bieżącej sesji.
- [x] Dodać potwierdzane usuwanie plików danych aplikacji z Dysku Google;
  działanie nie usuwa konta Google ani nie cofa jego uprawnień.
- Zweryfikować natywny przepływ OAuth dla Androida przez build aplikacji i test
  rzeczywistego dostępu do Google Drive; obecny build zatrzymuje się przed APK,
  bo brakuje Android SDK API 36/BuildTools 28.0.3 i włączonego Windows Developer
  Mode dla symlinków.
- Skonfigurować Android OAuth client dla nazwy pakietu i certyfikatu podpisującego; nie umieszczać sekretu klienta w APK.
- Sprawdzić wymagania Google Play dotyczące usuwania kont i danych dla finalnego modelu logowania; usuwanie danych aplikacji z Dysku jest już dostępne, ale trzeba potwierdzić, czy wymagany jest dodatkowy przepływ usuwania konta.
- Uzupełnić i opublikować politykę prywatności po przeglądzie prawnym, weryfikacji zachowania aplikacji oraz danych administratora; dodać link w aplikacji i w Google Play.
- Przygotować deklarację Health apps (Period Tracking), formularz Data safety i pozostałe wymagane deklaracje na podstawie zachowania wydania oraz wszystkich SDK.
- Zweryfikować target API 36+ w zbudowanym pakiecie Android; spełnić wymagania testów zamkniętych, jeśli dotyczą konta deweloperskiego.

- (tylko dla ludzi, AI nie dotyka) Jeśli nie jest możliwe sensowne zrobienie połączenia z google drive, zrezygnować z pomysłu i przejść na local db albo jakieś inne rozwiązanie zdalne, do przemyślenia
- tylko dla ludzi, ai nie dotyka: Możliwość narysowania linii podstawowej i zaznaczanie 6 niższych temperatur a reszta może się sama uzupełnić
- 