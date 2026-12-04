export function formatDuration(hours: number): string {
  const totalMin = Math.round(hours * 60)
  const h = Math.floor(totalMin / 60)
  const m = totalMin % 60
  return h === 0 ? `${m} min` : `${h} h ${String(m).padStart(2, '0')} min`
}

export function formatMiles(mi: number): string {
  return `${Math.round(mi).toLocaleString('en-US')} mi`
}

export function formatEta(iso: string, locale = 'en-US'): string {
  return new Date(iso).toLocaleString(locale, { weekday: 'short', hour: 'numeric', minute: '2-digit' })
}

/** Value for <input type="datetime-local"> (local wall-clock time, minute precision). */
export function toLocalInputValue(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** "+6 h (Fri 3 PM)" label for the forecast slider. */
export function forecastLabel(startIso: string, hour: number, locale = 'en-US'): string {
  const when = new Date(new Date(startIso).getTime() + hour * 3_600_000)
  const clock = when.toLocaleString(locale, { weekday: 'short', hour: 'numeric' })
  return hour === 0 ? `Now (${clock})` : `+${hour} h (${clock})`
}
