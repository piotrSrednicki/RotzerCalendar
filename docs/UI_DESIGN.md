# UI Design

## Design principles

- **Component style:** Use Material 3 components with the light theme only. Do not provide a dark theme or theme selector.
- **Calm and readable:** Use a warm, paper-inspired surface with clear hierarchy, generous spacing, and rounded cards. The interface should feel supportive and clinical without looking like a medical diagnostic tool.
- **Content framing:** Keep primary content within a readable centered width on wide
  screens, while preserving edge-to-edge scrolling on compact devices.
- **Soft elevation:** Cards use subtle, low-contrast elevation and a 16-pixel
  rounded shape. Primary actions use filled sage styling; destructive actions use
  terracotta only with explicit confirmation.
- **Accessible color:** Use warm cream (`#F8F6F0`) for page backgrounds, white (`#FFFFFF`) for cards, dark green-gray (`#26332B`) for primary text, and sage (`#526B5B`) for primary actions and temperature data. Use terracotta (`#C87968`) for bleeding and muted blue (`#6F9CAB`) for mucus. Pair color with text, icons, line styles, or markers; never encode meaning with color alone.
- **Consistent typography:** Use the app's single sans-serif font for all text. Reserve larger, heavier type for page titles and primary measurements; use compact uppercase labels for section context.
- **One theme:** The light theme is the only theme. Do not show a theme selector.
- **Thumb-friendly controls:** Keep primary actions near the lower part of the screen and prefer chips, steppers, and segmented choices to free-form entry where suitable.
- **Fast daily entry:** Design common morning temperature logging to take under 15 seconds, with quick controls and no unnecessary navigation.
- **Data transparency:** Google Drive is required for saved data. Never present sample or unsaved data as the user's own, and clearly distinguish loading, disconnected, and failed-save states.

## Shared navigation and shell

All main screens use a compact top bar with the app name and Drive connection status, a vertically scrollable content area, and a persistent bottom navigation with four destinations:

1. **Wykres** — current-cycle chart and today's observation.
2. **Cykle** — cycle history and statistics.
3. **Porównaj** — compare two or three cycles.
4. **Ustawienia** — Drive, measurement defaults, reminders, export, and information.

Highlight the active destination with both icon and label. Keep page content centered and readable on larger displays, while allowing charts to scroll horizontally.

## Welcome and Drive connection

Show this screen before the user reaches cycle data. Keep the introduction short: explain that the app helps record observations and view cycle charts. Show the medical disclaimer in a readable card and require acknowledgement before continuing.

Use one prominent action: **Zaloguj przez Google i połącz Dysk**. Beneath it, explain that an internet connection and Google Drive access are required to read and save data. On Android, request Drive authorization through the native Google authorization flow; do not ask for OAuth client secrets. For desktop development, explain the separate local OAuth configuration only when it is missing. While connecting, show progress and prevent duplicate submissions. On failure, explain that the account was not connected and offer retry. On success, confirm the connection and proceed to the chart.

If Drive has no app folder yet, explain that the app will create it. If an existing folder is found, indicate that data is being restored before showing the user's cycles. When no cycle has been saved yet, show a clearly marked illustrative chart with synthetic readings and explain that they are not saved and do not represent a medical norm or advice; keep the action to start a real cycle prominent.

## Wykres — current cycle

Order the page from quick status to detailed history:

1. App name, date, and Google Drive connection indicator.
2. Current cycle number and cycle day, with a shortcut to cycle history.
3. A prominent temperature card with today's value, time, measurement site, and disturbance status.
4. A compact, horizontally scrollable temperature chart with cycle-day and date labels.
5. A readable legend and aligned method-specific observation rows.
6. A summary of today's observation and a clear **Dodaj obserwację** action.

Use a sage temperature curve on a warm-white chart surface with thin, low-contrast grid lines. Apply the chart scale and temperature intervals defined in [ROTZER_METHOD.md](ROTZER_METHOD.md), with automatic scaling when readings require it. Display disturbed readings as hollow markers and include a visible disturbance label. Do not rely on the marker color alone. Tapping any chart day opens its observation, whether current or historical. The add action opens the entry form for today.

The chart's top rows display cycle day, calendar date, and measurement time. Below the temperature plot, align method-specific observation rows according to [ROTZER_METHOD.md](ROTZER_METHOD.md). Keep labels readable while scrolling horizontally. Calculate or allow adjustment of the cover line according to that reference.

Use the chart as the primary route into observation editing: selecting any day opens its saved observation, while the add action creates an entry for the current day. The full-screen chart and historical cycle chart must use the same markers, labels, and interaction behavior.

Provide a compact, accessible day selector with the chart so each displayed
cycle day can be opened or filled in, including days without a saved
observation. Distinguish days with saved entries from empty days and open the
observation form preselected to the chosen date.

## Full chart and cycle detail

The full chart expands the current chart to show the complete cycle. Keep the selected cycle and date range visible in the header, and provide a control to switch cycles without returning to the history page.

Align method-specific chart rows by cycle day according to [ROTZER_METHOD.md](ROTZER_METHOD.md). Make chart labels legible while scrolling horizontally. Tapping a day opens the corresponding editable observation.

Below the chart, show entered daily values in horizontally scrollable,
cycle-day-aligned columns. Display the recorded temperature/time/site, bleeding,
mucus sensation and qualities, explicitly marked mucus peak, entered cervix
observations, temperature-disturbance reasons, secondary observations, and
notes. Show missing fields as missing rather than deriving or interpreting
fertility status.

For a selected cycle, show a compact summary of cycle and method-derived metrics defined in [ROTZER_METHOD.md](ROTZER_METHOD.md). Distinguish user-entered values from calculated results, and label unavailable results clearly.

Provide visible, non-diagnostic rule assistance on the chart. Highlight the relevant temperature observations and show the result or next step according to [ROTZER_METHOD.md](ROTZER_METHOD.md). Present historical rule-based statistics using the same reference. Explain that these are informational observations, not diagnoses or guarantees.

## Observation entry and editing

Open the same compact bottom sheet for a new observation or an existing one. For edits, prefill saved values and show the selected date. Older entries should have a subtle **Edytujesz wcześniejszy pomiar** notice.

Organize the form in this order:

1. Selected observation date.
2. Basal temperature, with a large numeric value and `−` / `+` steppers in 0.05 °C increments.
3. Measurement time and site.
4. Method-defined observation choices from [ROTZER_METHOD.md](ROTZER_METHOD.md).
5. Optional/advanced method-defined observations.
6. Optional free-text notes.
7. A prominent **Zapisz obserwację** action.

Use segmented controls and chips for predefined choices. Avoid requiring text entry for common daily observations. Clearly identify selected options and preserve all existing values when editing.

When a temperature is marked as disturbed, show that state clearly in the form and corresponding chart marker. Offer disturbance tags from [ROTZER_METHOD.md](ROTZER_METHOD.md).

Use a clear disturbance toggle followed by reason chips. For temperature entry, provide thumb-friendly `−` / `+` steppers in 0.05 °C increments.

After save, confirm whether Drive accepted the update and refresh the affected chart and statistics. If the save fails or Drive is unavailable, state that changes were not saved and provide a retry action. If an edit affects a calculated peak or temperature shift, make the recalculation apparent and identify the updated result.

## Cykle — history

Place descriptive statistics above the chronological cycle list: average length
and recent range for up to the six most recently completed cycles. Do not include
ongoing cycles in those statistics. Show an honest empty state until a cycle has
been completed. Each cycle card should show cycle dates, current/completed
status, length when completed, and method-based metrics defined in
[ROTZER_METHOD.md](ROTZER_METHOD.md):

- Cycle number and current/completed status.

Selecting a card opens that cycle's detail chart. Older cycles and their observations must be editable directly from their detail view. Provide simple filters or sorting only when they help users locate a cycle; keep the unfiltered chronological list as the default.

For an empty history, explain that the first cycle can be started by adding an observation and recording the first day of bleeding. Do not display fabricated cycle statistics.

## Porównaj — cycle comparison

Place cycle selection before the graph. Allow selection of two or three cycles and show each selection as a removable chip. Offer alignment choices according to [ROTZER_METHOD.md](ROTZER_METHOD.md).

Show the overlaid temperature graph below the controls. Keep the cycle legend near the graph and use consistent, distinct line styles or markers as well as color. Below it, show the method-defined comparison metrics.

If required data is missing from a selected cycle, keep the cycle visible and explain which value cannot be compared. Do not invent values or silently omit a selected cycle.

Explicitly identify cycles with no recorded temperatures, missing mucus-peak
markers when peak alignment is selected, and cycles still in progress whose
length is not yet known. Keep incomplete cycles visible in the comparison.

## Ustawienia — settings

Use grouped cards in this order:

1. **Dane i konto:** Google Drive connection state, app folder, and most recent successful Drive read/write in the current app session, plus a connect/reconnect action. Provide a destructive **Usuń moje dane aplikacji z Dysku** action with explicit confirmation describing which app-owned files will be deleted and clarifying that it does not delete the Google account or revoke OAuth access. Do not imply that the access timestamp is persisted or guarantees a current network connection.
2. **Pomiary:** Default measurement time and measurement site, saved to the
   user's Google Drive and prefilled for new observations.
3. **Przypomnienia:** Daily reminder status and time. Until Android notification
   scheduling is implemented, show an unavailable state; do not show an
   interactive toggle or imply that a reminder is scheduled.
4. **Eksport:** Export an individual cycle chart or all charts as PNG or PDF.
5. **Informacje:** Method reference, medical disclaimer, and privacy-policy
   status. Show a link only after a public policy URL has been published; do not
   present a project-documentation draft as the user-facing policy.

Include a short Polish usage tutorial in Settings that explains starting a
cycle, saving daily observations to Google Drive, reviewing and editing history,
comparing cycles, and exporting charts. State that the app does not diagnose or
provide medical advice.

Do not include a theme selector. If Drive is disconnected, show a prominent status and explain that saved data requires reconnecting to Google Drive.

## Export flow

Let users choose an individual cycle or all cycles, then select PNG or PDF. Show the selected scope and format before export. Indicate progress and clearly confirm where the export was saved in Google Drive. If export or upload fails, identify the failure and offer retry; do not show a success state prematurely.

## Common system states

- **Loading:** Preserve the destination's layout and show progress near the content being loaded. Avoid replacing the whole app with a blank screen.
- **Disconnected:** Clearly indicate Drive is unavailable, explain that saved data cannot currently be read or written, and provide a reconnect action.
- **Empty:** Explain what the user can do next, without showing example measurements as if they were real.
- **Error:** State what failed and whether the attempted change was saved. Provide a relevant retry or recovery action.
- **Save success:** Confirm the saved observation and reflect it in the chart and cycle summaries.
