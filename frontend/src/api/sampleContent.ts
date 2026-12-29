export const BREAD_POST_ID = 9;
export const HIDDEN_POST_ID = 13;

interface SamplePost {
  id: number;
  title: string;
  author: string;
  date: string;
  comments: number;
  content: string;
  hidden?: boolean;
}

export const SAMPLE_POSTS: SamplePost[] = [
  { id: 13, title: "Things I shouted at my printer", author: "tomas", date: "2026-12-29T08:10:00", comments: 0, hidden: true,
    content: "This is the complete list, in order, from Monday to Friday." },
  { id: 12, title: "I fixed my grandmother’s radio and now it only plays one station", author: "marta_k", date: "2026-12-28T10:30:00", comments: 14,
    content: "It sat on her kitchen shelf for thirty years. I replaced two capacitors, cleaned the dial, and it came back to life on a single frequency that nobody in the house can identify.\n\nIt plays accordion music, mostly. My grandmother says it always did." },
  { id: 11, title: "Night trains are slower, and that is the point", author: "oleh", date: "2026-12-27T21:15:00", comments: 31,
    content: "The flight takes ninety minutes. The train takes eleven hours, and for most of them there is nothing to do except look out of a dark window and finish a thought.\n\nI arrived tired, on time, and with a plan for the whole year." },
  { id: 9, title: "The bread failed eleven times", author: "tomas", date: "2026-12-24T17:40:00", comments: 47,
    content: "I kept the first loaf as a doorstop. By the fourth I had a notebook, and by the eighth I had an argument with my oven that I am still not sure I won.\n\nThe recipe has four ingredients: flour, water, salt and time. I measured the first three to the gram. The fourth I treated as a suggestion, because the book said “until doubled” and I had a train to catch.\n\nAttempts five to seven went into the oven too early. They looked fine from outside. Inside they had the texture of a wet sponge, and my flatmate, who is a kind person, asked whether it was meant to be cake.\n\nWhat changed was not the recipe. I put a rubber band around the jar at the height of the dough, and I stopped looking at the clock. When the dough reached twice the band, it was ready. In December, in my kitchen, that takes nine hours. In July it took four.\n\nLoaf twelve is on the table now. It is slightly burnt on one side and it leans to the left. I have eaten half of it standing up." },
  { id: 8, title: "A week without notifications", author: "june", date: "2026-12-21T09:00:00", comments: 22,
    content: "On Monday I turned off every sound, badge and banner. By Wednesday I had missed one birthday, two meetings and about four hundred things that did not matter.\n\nI turned the birthdays back on." },
  { id: 7, title: "Learning to read a paper map at thirty-four", author: "ines", date: "2026-12-18T14:20:00", comments: 6,
    content: "Contour lines close together mean steep. I knew that as a fact for years, and then I learned it with my knees." },
  { id: 6, title: "What my neighbour’s dog knows about the weather", author: "kasper", date: "2026-12-15T07:45:00", comments: 3,
    content: "He lies on the left side of the porch when it will be dry, and on the right side when it will rain. I have been keeping a table since October." },
  { id: 5, title: "The umbrella that keeps coming back", author: "june", date: "2026-12-11T18:05:00", comments: 9,
    content: "I have left it on two buses, in a library and at a wedding. Every time, someone has posted it back to me. My address is not on it." },
  { id: 4, title: "Tea at four, whatever happens", author: "marta_k", date: "2026-12-08T16:00:00", comments: 12,
    content: "The rule is simple: at four o’clock the kettle goes on, and nobody may talk about work until the cups are empty." },
  { id: 3, title: "A key that fits nothing we own", author: "oleh", date: "2026-12-05T11:25:00", comments: 18,
    content: "We found it behind the kitchen drawer. It is brass, heavy, and older than the house. We have tried every lock on our street." },
  { id: 2, title: "My tomato plant survived the move", author: "ines", date: "2026-12-02T12:50:00", comments: 5,
    content: "Four hundred kilometres on the back seat, with a seat belt. It lost two leaves and gained a flower." },
  { id: 1, title: "Cycling home in the dark", author: "kasper", date: "2026-11-29T19:35:00", comments: 0,
    content: "The lamp shows about four metres of road. It turns out that four metres is enough, as long as you keep moving." },
];

export interface SampleComment {
  author: string;
  date: string;
  content: string;
  kind?: "auto" | "hidden";
}

export const BREAD_COMMENTS: SampleComment[] = [
  { author: "priya", date: "2026-12-24T18:20:00", content: "The rubber band trick should be on page one of every bread book." },
  { author: "tomas", date: "2026-12-24T18:50:00", kind: "auto", content: "Thanks for reading! The jar in the story is an ordinary one-litre jar, and any straight-sided glass works just as well." },
  { author: "oleh", date: "2026-12-24T21:07:00", content: "Mine leans to the left too. It is the oven, not you: turn the loaf round after twenty minutes and put a tray on the shelf below to slow down the bottom heat." },
  { author: "someone", date: "2026-12-24T22:41:00", kind: "hidden", content: "" },
  { author: "sunday_solder", date: "2026-12-25T09:12:00", content: "Nine hours!" },
];

export const MORE_COMMENTS: Omit<SampleComment, "date">[] = [
  { author: "ines", content: "I read this twice and sent it to my brother." },
  { author: "kasper", content: "Please write a second part." },
  { author: "june", content: "This happened to me as well, on a much smaller scale." },
  { author: "priya", content: "The last line made my morning." },
  { author: "marta_k", content: "How long did it take you, all together?" },
];
