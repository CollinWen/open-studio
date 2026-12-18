/**
 * formatPhone: a phone number as people write it, for the settings page.
 * A North American number (+1 and ten digits) reads "+1 (555) 123-4567";
 * any other is left as stored ("+442079460958").
 *
 * Used by PhoneLinkSetting.
 */

export function formatPhone(phone: string): string {
  const match = /^\+1(\d{3})(\d{3})(\d{4})$/.exec(phone);
  return match ? `+1 (${match[1]}) ${match[2]}-${match[3]}` : phone;
}
