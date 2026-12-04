import { useEffect, useId, useState } from 'react'
import { searchPlaces } from '../api'
import { useDebounced } from '../hooks/useDebounced'
import type { Place } from '../types'

interface Props {
  label: string
  value: Place | null
  onChange: (place: Place | null) => void
  error?: string
}

export function PlaceInput({ label, value, onChange, error }: Props) {
  const id = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [options, setOptions] = useState<Place[]>([])
  const [open, setOpen] = useState(false)
  const [failed, setFailed] = useState(false)
  const debounced = useDebounced(text, 350)

  // Keep the text in sync when the parent sets the place (e.g. the quick example).
  const [seen, setSeen] = useState(value)
  if (value !== seen) {
    setSeen(value)
    if (value) setText(value.label)
  }

  const searching = !value && debounced.trim().length >= 3
  const visible = searching ? options : []

  useEffect(() => {
    if (!searching) return
    const ctrl = new AbortController()
    searchPlaces(debounced, ctrl.signal)
      .then((res) => {
        setOptions(res)
        setFailed(false)
      })
      .catch((err) => {
        if (!(err instanceof DOMException && err.name === 'AbortError')) setFailed(true)
      })
    return () => ctrl.abort()
  }, [debounced, searching])

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        value={text}
        autoComplete="off"
        placeholder="City, address or place"
        aria-invalid={Boolean(error)}
        onChange={(e) => {
          setText(e.target.value)
          if (value) onChange(null)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {open && visible.length > 0 && (
        <ul className="suggestions" role="listbox">
          {visible.map((o) => (
            <li key={`${o.label}:${o.lat}`}>
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault()
                  onChange(o)
                  setOpen(false)
                }}
              >
                {o.label}
              </button>
            </li>
          ))}
        </ul>
      )}
      {failed && !value && <p className="hint">Search is unavailable right now. Try again in a moment.</p>}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
