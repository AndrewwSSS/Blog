export const TITLE_MAX = 200;
export const POST_MAX = 20_000;
export const COMMENT_MAX = 2_000;
export const USERNAME_MIN = 3;
export const USERNAME_MAX = 32;
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;
export const REPLY_AFTER_MAX_SECONDS = 24 * 60 * 60;

const SECONDS_PER_UNIT = { minutes: 60, hours: 3600 } as const;
export type DelayUnit = keyof typeof SECONDS_PER_UNIT;

const number = new Intl.NumberFormat("en-GB");
export const formatNumber = (value: number) => number.format(value);

/** Counts characters like the API does: an emoji is one character, not two. */
export const countCharacters = (text: string) => [...text].length;

export function checkText(name: string, value: string, max: number): string | undefined {
  if (!value.trim()) return `${name} can’t be empty.`;
  const extra = countCharacters(value) - max;
  if (extra > 0) {
    return `${name} is ${formatNumber(extra)} ${extra === 1 ? "character" : "characters"} too long. The limit is ${formatNumber(max)}.`;
  }
}

export function checkUsername(value: string): string | undefined {
  const length = countCharacters(value);
  if (length < USERNAME_MIN || length > USERNAME_MAX) {
    return `Use ${USERNAME_MIN} to ${USERNAME_MAX} characters.`;
  }
}

export function checkEmail(value: string): string | undefined {
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return "Enter an email address like name@example.com.";
}

export function checkNewPassword(value: string): string | undefined {
  const length = countCharacters(value);
  if (length < PASSWORD_MIN) return `Use at least ${PASSWORD_MIN} characters.`;
  if (length > PASSWORD_MAX) return `Use at most ${PASSWORD_MAX} characters.`;
}

export function delayToSeconds(value: string, unit: DelayUnit): number {
  return value.trim() === "" ? NaN : Math.round(Number(value) * SECONDS_PER_UNIT[unit]);
}

export function secondsToDelay(seconds: number): { value: string; unit: DelayUnit } {
  const unit = seconds >= SECONDS_PER_UNIT.hours && seconds % SECONDS_PER_UNIT.hours === 0 ? "hours" : "minutes";
  return { value: String(Number((seconds / SECONDS_PER_UNIT[unit]).toFixed(2))), unit };
}

export function checkDelay(seconds: number): string | undefined {
  if (!(seconds >= 1 && seconds <= REPLY_AFTER_MAX_SECONDS)) {
    return "Enter a delay of more than 0 minutes and up to 24 hours.";
  }
}
