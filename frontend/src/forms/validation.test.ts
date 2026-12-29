import { describe, expect, it } from "vitest";
import { ApiError } from "../api/types";
import { describeError } from "./errors";
import { checkDelay, checkEmail, checkNewPassword, checkText, checkUsername, delayToSeconds, secondsToDelay } from "./validation";

describe("checkText", () => {
  it("accepts text up to the limit", () => {
    expect(checkText("The title", "a".repeat(200), 200)).toBeUndefined();
  });

  it("says how many characters are over the limit", () => {
    expect(checkText("The title", "a".repeat(201), 200)).toBe("The title is 1 character too long. The limit is 200.");
    expect(checkText("The post", "a".repeat(21_500), 20_000)).toContain("1,500 characters too long");
  });

  it("counts an emoji as one character, like the API", () => {
    expect(checkText("The title", "🍞".repeat(200), 200)).toBeUndefined();
  });

  it("rejects empty text and spaces", () => {
    expect(checkText("The comment", "", 10)).toBe("The comment can’t be empty.");
    expect(checkText("The comment", " \n ", 10)).toBe("The comment can’t be empty.");
  });
});

describe("account fields", () => {
  it.each([["ab", false], ["abc", true], ["a".repeat(32), true], ["a".repeat(33), false]])("username %s", (value, valid) => {
    expect(checkUsername(value) === undefined).toBe(valid);
  });

  it.each([["name@example.com", true], ["name@example", false], ["name example.com", false], ["", false]])("email %s", (value, valid) => {
    expect(checkEmail(value) === undefined).toBe(valid);
  });

  it.each([[7, false], [8, true], [128, true], [129, false]])("password of %i characters", (length, valid) => {
    expect(checkNewPassword("p".repeat(length)) === undefined).toBe(valid);
  });
});

describe("reply delay", () => {
  it.each([["30", "minutes", 1800], ["1.5", "hours", 5400], ["24", "hours", 86_400]] as const)("%s %s is allowed", (value, unit, seconds) => {
    expect(delayToSeconds(value, unit)).toBe(seconds);
    expect(checkDelay(seconds)).toBeUndefined();
  });

  it.each([["0", "minutes"], ["-5", "minutes"], ["24.1", "hours"], ["", "hours"], ["soon", "hours"]] as const)("%s %s is rejected", (value, unit) => {
    expect(checkDelay(delayToSeconds(value, unit))).toBeDefined();
  });

  it("shows whole hours as hours and the rest as minutes", () => {
    expect(secondsToDelay(7200)).toEqual({ value: "2", unit: "hours" });
    expect(secondsToDelay(5400)).toEqual({ value: "90", unit: "minutes" });
  });
});

describe("describeError", () => {
  it("tells how long to wait after too many attempts", () => {
    expect(describeError(new ApiError(429, "", 45))).toBe("Too many attempts. Try again in 45 seconds.");
    expect(describeError(new ApiError(429, "", 61))).toBe("Too many attempts. Try again in 2 minutes.");
    expect(describeError(new ApiError(429, ""))).toBe("Too many attempts. Try again later.");
  });

  it("has a message for unknown errors", () => {
    expect(describeError(new TypeError("Failed to fetch"))).toContain("Check your connection");
  });
});
