// Professional English display labels for default database role identifiers.
// Internal role identifiers, permission mappings and API payloads stay unchanged.
const ROLE_DISPLAY_LABELS = {
  'Responsable GMAO': 'SRMS-MATE Manager',
  'Technicien prod': 'Production Technician',
  'Technicien maintenance': 'Maintenance Technician',
  'Opérateur prod': 'Production Operator',
  Magasinier: 'Warehouse Storekeeper',
}

export function displayRoleName(role) {
  if (!role) return ''
  return ROLE_DISPLAY_LABELS[role] || role
}

export default { ROLE_DISPLAY_LABELS, displayRoleName }
