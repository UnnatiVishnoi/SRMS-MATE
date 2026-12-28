import {
  EQUIPMENT_STATUS,
  EQUIPMENT_STATUS_COLORS,
  INTERVENTION_STATUS_COLORS,
} from "./constants";

// ============================================
// COLOR FUNCTIONS
// ============================================

/**
 * Returns the color associated with an equipment status
 * @param {string} status - The equipment status
 * @returns {string} The corresponding color
 */
export function getStatusColor(code) {
  return EQUIPMENT_STATUS_COLORS[code] || "grey";
}

/**
 * Returns the label associated with an equipment status code
 * @param {string} code
 * @returns  {string} The status label
 */
export function getStatusLabel(code) {
  return EQUIPMENT_STATUS[code] || "Unknown";
}


/**
 * Returns the color associated with a failure level
 * @param {string} level - The failure level
 * @returns {string} The corresponding color
 */
export function getFailureLevelColor(level) {
  return EQUIPMENT_STATUS_COLORS[level] || "grey";
}

/**
 * Returns the color (Vuetify token) associated with a work order status
 * @param {string} statusCode
 * @returns {string}
 */
export function getInterventionStatusColor(statusCode) {
  return INTERVENTION_STATUS_COLORS[statusCode] || "grey";
}

// ============================================
// FORMATTING FUNCTIONS
// ============================================

/**
 * Formats a date in US format (MM/DD/YYYY)
 * @param {string} dateString - The date to format
 * @returns {string} The formatted date
 */
export function formatDate(dateString) {
  if (!dateString) return "Not specified";
  const date = new Date(dateString);
  return date.toLocaleDateString("en-US", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

/**
 * Formats a date and time in US format
 * @param {string} dateString - The date to format
 * @returns {string} The formatted date and time
 */
export function formatDateTime(dateString) {
  if (!dateString) return "Not specified";
  const date = new Date(dateString);
  return date.toLocaleString("en-US", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}



/**
 * Formats a duration (HH:MM:SS) into a readable string (e.g. "1h 30m")
 * @param {timedelta} hour - The duration to format in HH:MM:SS
 * @returns {string} The formatted duration
 */
export function formatDuration(duration) {
  if (!duration) return "Not specified";

  const rawValue = String(duration).trim();
  const match = rawValue.match(/^(?:(\d+)\s+)?(\d+):([0-5]\d)(?::([0-5]\d)(?:\.\d+)?)?$/);
  if (!match) return rawValue;

  const days = Number(match[1] || 0);
  const hours = Number(match[2] || 0);
  const minutes = Number(match[3] || 0);
  const seconds = Number(match[4] || 0);
  const totalHours = (days * 24) + hours;

  let result = "";
  if (totalHours > 0) result += `${totalHours}h `;
  if (minutes > 0) result += `${minutes}m `;
  if (seconds > 0) result += `${seconds}s`;

  if (!result.trim()) return "0m";
  
  return result.trim();
}

/**
 * Converts a duration in "X days Y:MM" format to "HH:MM" for time inputs
 * @param {string} value - The duration to convert
 * @returns {string} The duration in "HH:MM" format, or an empty string if the format is invalid
 */
export const toTimeInputValue = (value) => {
	if (value === null || value === undefined) return '';
	const rawValue = String(value).trim();
	if (!rawValue) return '';

  const match = rawValue.match(/^(?:(\d+)\s+)?(\d+):(\d{2})(?::\d{2}(?:\.\d+)?)?$/);
	if (!match) return '';

	const days = Number(match[1] || 0);
	const hours = Number(match[2] || 0);
	const minutes = Number(match[3] || 0);
	if (!Number.isFinite(days) || !Number.isFinite(hours) || !Number.isFinite(minutes)) return '';

	const totalHours = (days * 24) + hours;
  if (minutes > 59) return '';

  return `${String(totalHours)}:${String(minutes).padStart(2, '0')}`;
};

export const formatCalendarDate = (value) => {
  if (value == null || value === '') return "—";
  if (typeof value === 'number' && value <= 0) return "—";

  let date;

  if (typeof value === 'string') {
    date = new Date(value + 'T00:00:00');
  }
  else if (typeof value === 'number' && value > 10000000000) {
    date = new Date(value);
  }
  else if (typeof value === 'number') {
    const ORDINAL_EPOCH = 719162; 
    const daysFromEpoch = value - ORDINAL_EPOCH;
    date = new Date(Date.UTC(1970, 0, 1 + daysFromEpoch));
  }
  else {
    return "—";
  }

  if (isNaN(date.getTime())) return "—";

  return date.toLocaleDateString("en-US", { timeZone: 'UTC' });
};