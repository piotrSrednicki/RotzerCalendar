# UI Design

## Design principles

- **Component style:** Use Material 3 components with the light theme only. Do not provide a dark theme or theme selector.
- **Calm and readable:** Use a warm, paper-inspired surface with clear hierarchy, generous spacing, and rounded cards. The interface should feel supportive and clinical without looking like a medical diagnostic tool.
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

Use one prominent action: **Zaloguj przez Google i połącz Dysk**. Beneath it, explain that an internet connection and Google Drive access are required to read and save data. While connecting, show progress and prevent duplicate submissions. On failure, explain that the account was not connected and offer retry. On success, confirm the connection and proceed to the chart.

If Drive has no app folder yet, explain that the app will create it. If an existing folder is found, indicate that data is being restored before showing the user's cycles.

## Wykres — current cycle

Order the page from quick status to detailed history:

1. App name, date, and Google Drive connection indicator.
2. Current cycle number and cycle day, with a shortcut to cycle history.
3. A prominent temperature card with today's value, time, measurement site, and disturbance status.
4. A compact, horizontally scrollable temperature chart with cycle-day and date labels.
5. A readable legend and aligned observation rows for bleeding, mucus, and cervix.
6. A summary of today's observation and a clear **Dodaj obserwację** action.

Use a sage temperature curve on a warm-white chart surface with thin, low-contrast 0.05 °C grid lines. Default the viewport to 36.0 °C–37.5 °C and scale automatically when readings require it. Display disturbed readings as hollow markers and include a visible disturbance label. Do not rely on the marker color alone. Tapping any chart day opens its observation, whether current or historical. The add action opens the entry form for today.

The chart's top rows display cycle day, calendar date, and measurement time. Below the temperature plot, align observation rows for bleeding, mucus sensation and quality, mucus peak, cervix indicators, and notes. Keep labels readable while scrolling horizontally. Calculate or allow adjustment of the cover line according to [ROTZER_METHOD.md](ROTZER_METHOD.md).

Use the chart as the primary route into observation editing: selecting any day opens its saved observation, while the add action creates an entry for the current day. The full-screen chart and historical cycle chart must use the same markers, labels, and interaction behavior.

## Full chart and cycle detail

The full chart expands the current chart to show the complete cycle. Keep the selected cycle and date range visible in the header, and provide a control to switch cycles without returning to the history page.

Align chart rows by cycle day: temperature, bleeding, mucus sensation and quality, mucus peak, cervix indicators, and notes. Make chart labels legible while scrolling horizontally. Tapping a day opens the corresponding editable observation.

For a selected cycle, show a compact summary of cycle length, mucus peak day, temperature-shift day, and luteal-phase length above the chart. Distinguish user-entered values from calculated results, and label unavailable results clearly.

## Observation entry and editing

Open the same compact bottom sheet for a new observation or an existing one. For edits, prefill saved values and show the selected date. Older entries should have a subtle **Edytujesz wcześniejszy pomiar** notice.

Organize the form in this order:

1. Selected observation date.
2. Basal temperature, with a large numeric value and `−` / `+` steppers in 0.05 °C increments.
3. Measurement time and site.
4. Menstruation / bleeding options.
5. Mucus sensation and quality.
6. Cervix characteristics, grouped as an optional/advanced section.
7. Secondary indicators and disturbance tags.
8. Optional free-text notes.
9. A prominent **Zapisz obserwację** action.

Use segmented controls and chips for predefined choices. Avoid requiring text entry for common daily observations. Clearly identify selected options and preserve all existing values when editing.

When a temperature is marked as disturbed, show that state clearly in the form and corresponding chart marker. Offer disturbance tags from [ROTZER_METHOD.md](ROTZER_METHOD.md).

Use a clear disturbance toggle followed by reason chips. For temperature entry, provide thumb-friendly `−` / `+` steppers in 0.05 °C increments.

After save, confirm whether Drive accepted the update and refresh the affected chart and statistics. If the save fails or Drive is unavailable, state that changes were not saved and provide a retry action. If an edit affects a calculated peak or temperature shift, make the recalculation apparent and identify the updated result.

## Cykle — history

Place aggregate statistics above the chronological cycle list. The summary can show average cycle length and the recent range. Each cycle card should include:

- Cycle number and date range.
- Current/completed status and cycle duration.
- Mucus peak day.
- Temperature-shift day.
- Luteal-phase length.

Selecting a card opens that cycle's detail chart. Older cycles and their observations must be editable directly from their detail view. Provide simple filters or sorting only when they help users locate a cycle; keep the unfiltered chronological list as the default.

For an empty history, explain that the first cycle can be started by adding an observation and recording the first day of bleeding. Do not display fabricated cycle statistics.

## Porównaj — cycle comparison

Place cycle selection before the graph. Allow selection of two or three cycles and show each selection as a removable chip. Offer a two-option alignment control: **Dzień cyklu** or **Szczyt śluzu**.

Show the overlaid temperature graph below the controls. Keep the cycle legend near the graph and use consistent, distinct line styles or markers as well as color. Below it, show a compact comparison table for cycle length, pre-ovulatory phase, cover-line temperature, mucus peak, and post-ovulatory phase.

If required data is missing from a selected cycle, keep the cycle visible and explain which value cannot be compared. Do not invent values or silently omit a selected cycle.

## Ustawienia — settings

Use grouped cards in this order:

1. **Dane i konto:** Google Drive connection state, account or folder status, last successful access, and connect/reconnect action.
2. **Pomiary:** Default measurement time and measurement site.
3. **Przypomnienia:** Daily reminder status and time.
4. **Eksport:** Export an individual cycle chart or all charts as PNG or PDF.
5. **Informacje:** Rötzer method information, medical disclaimer, and privacy policy.

Do not include a theme selector. If Drive is disconnected, show a prominent status and explain that saved data requires reconnecting to Google Drive.

## Export flow

Let users choose an individual cycle or all cycles, then select PNG or PDF. Show the selected scope and format before export. Indicate progress and clearly confirm where the export was saved in Google Drive. If export or upload fails, identify the failure and offer retry; do not show a success state prematurely.

## Common system states

- **Loading:** Preserve the destination's layout and show progress near the content being loaded. Avoid replacing the whole app with a blank screen.
- **Disconnected:** Clearly indicate Drive is unavailable, explain that saved data cannot currently be read or written, and provide a reconnect action.
- **Empty:** Explain what the user can do next, without showing example measurements as if they were real.
- **Error:** State what failed and whether the attempted change was saved. Provide a relevant retry or recovery action.
- **Save success:** Confirm the saved observation and reflect it in the chart and cycle summaries.
