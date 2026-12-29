const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" });
const dayAndTime = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const month = new Intl.DateTimeFormat("en-GB", { month: "long" });

export const formatDay = (iso: string) => day.format(new Date(iso));
export const formatDayAndTime = (iso: string) => dayAndTime.format(new Date(iso)).replace(" at ", ", ");
export const postmarkDate = (iso: string) => {
  const date = new Date(iso);
  return { day: String(date.getDate()), month: month.format(date).slice(0, 3) };
};
