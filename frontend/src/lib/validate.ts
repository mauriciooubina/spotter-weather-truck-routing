export const MAX_LOAD_LBS = 80_000

export interface FormValues {
  originSelected: boolean
  destinationSelected: boolean
  load: string
  departure: string
}

export type FormErrors = Partial<Record<'origin' | 'destination' | 'load' | 'departure', string>>

export function validateForm(values: FormValues, now: Date = new Date()): FormErrors {
  const errors: FormErrors = {}
  if (!values.originSelected) errors.origin = 'Pick an origin from the suggestions.'
  if (!values.destinationSelected) errors.destination = 'Pick a destination from the suggestions.'

  const load = Number(values.load)
  if (values.load.trim() === '' || !Number.isFinite(load)) errors.load = 'Enter the cargo weight in lb.'
  else if (!Number.isInteger(load) || load <= 0) errors.load = 'Weight must be a positive whole number of lb.'
  else if (load > MAX_LOAD_LBS) errors.load = `Weight cannot exceed ${MAX_LOAD_LBS.toLocaleString('en-US')} lb (US gross limit).`

  const departure = new Date(values.departure)
  if (Number.isNaN(departure.getTime())) errors.departure = 'Choose a departure date and time.'
  else if (departure.getTime() < now.getTime() - 2 * 3_600_000) errors.departure = 'Departure cannot be in the past.'
  else if (departure.getTime() > now.getTime() + 7 * 86_400_000) errors.departure = 'Forecasts are only reliable up to 7 days ahead.'
  return errors
}
