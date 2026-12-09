import { clean, cleanMultiline, toInt } from './text.js';

export const LOCATIONS = ['downtown', 'nile', 'pyramids', 'maadi', 'other'];
export const UNIT_TYPES = ['studio', 'luxury_studio', 'one_bedroom', 'two_bedroom', 'other'];
export const UNIT_STATUSES = ['ready', 'dirty', 'maintenance', 'out_of_service'];

// Returns { value, errors } where errors maps field -> i18n key.
export function validateUnit(input) {
  const errors = {};
  const value = {
    code: clean(input.code, 20).toUpperCase(),
    name: clean(input.name, 120),
    location: clean(input.location, 20),
    type: clean(input.type, 20),
    capacity: toInt(input.capacity, { min: 1, max: 20 }),
    basePrice: toInt(input.basePrice ?? 0, { min: 0, max: 1_000_000 }),
    status: clean(input.status || 'ready', 20),
    notes: cleanMultiline(input.notes, 1000),
    active: input.active === 'on' || input.active === true || input.active === 'true',
  };
  if (!/^[A-Z0-9-]{1,20}$/.test(value.code)) errors.code = 'err.required';
  if (!value.name) errors.name = 'err.required';
  if (!LOCATIONS.includes(value.location)) errors.location = 'err.choice';
  if (!UNIT_TYPES.includes(value.type)) errors.type = 'err.choice';
  if (value.capacity === null) errors.capacity = 'err.number';
  if (value.basePrice === null) errors.basePrice = 'err.number';
  if (!UNIT_STATUSES.includes(value.status)) errors.status = 'err.choice';
  return { value, errors };
}
