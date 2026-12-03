REVIEW D, levels 17-32, 2026-12-03, 214 questions checked (40 typed)

Scope: every question with lv 17 to 32 in chem1211-final-game.html (Q indexes 288 to 501; 15 are boss-only). Data loaded the way tools/final/contract.mjs loads it; the page's own `norm` was extracted from the built page and run in node.

Sources read: Final Exam and Exam 3 study guides; Handouts 13 to 17; Chapter 4 Part 2 worksheet KEY; Chapter 6 worksheet KEY; lecture slides Oct 16 to Nov 13 (bond energy/length table on Oct 19 p7, polarity cutoffs on Oct 21 p8, chlorite verdict on Oct 21, Handout 15 answers on Nov 2 p2, amalgam on Nov 4/6, 2.67 M on Nov 9).

Where to edit: the questions for these levels come from tools/exam3/data.js (stored there with Exam 3 level numbers, so lv 18 here is lv 2 there), and lesson text from tools/exam3/lessons.html. The replacement `re` values below are written as JS string literals, exactly as they appear in the source (doubled backslashes).

Test harness: the scratchpad files reviewD_grade.mjs (current patterns) and reviewD_newre.mjs (proposed patterns). Every proposed pattern below was run through the page's `norm`. All 22 accept every correct form listed and reject every wrong form listed: 0 failures.

## Results by category

- WRONG-KEY: none. Every keyed answer was recomputed (all numeric ones, with sig figs, using the exam table's H 1.0079 as well as 1.008). Every distractor was checked and none is also correct.
- AMBIGUOUS: none. No stem gives its own answer away.
- MATH: none. Every intermediate number in the explanations checks out. Examples: Fe(NO3)3 241.857 and 17.37 %; the 11.89 % distractor = Fe(NO3) 117.849; PF2Cl3 175.33 and 60.66 %, with the 60.77 % distractor = 106.359 ÷ 175.03; Na2S2O3 158.11 and 0.244 M; NaBr 118.3 g ÷ 1080 g = 10.96, so 11.0 %; empirical formula moles 4.341/13.03/2.171, 5.547/11.09/1.387, 1.247/3.750, 7.128/14.27. Bond energies and lengths in the explanations match the Oct 19 slide (C=O 736 kJ/mol and 120 pm, C-O 360 and 143, N-N 163).
- GRADER: 22 findings (1 to 22). No wrong form is accepted anywhere: wrong sign (-24, -0.0466, −1.0), wrong power of ten, wrong unit (7.50 mol, 0.0466 g, 75 L) and short sig figs (7.5, 18, 0.5, 10, 11) are all rejected. Every defect is a correct form being rejected. The new `norm` caused no regression: no answer in 17-32 has a minus before a digit, and "dipole-dipole", "non-polar", "twenty-four" and "e-" still normalize correctly. The rejections come from patterns written before levels 33-37 adopted the unit-word and scientific-notation style, as in `^(40\.0|4\.00x10\^1)((ml|milliliters?|millilitres?)(of)?(naoh)?)?$`.
- LESSON: 1 finding (23).
- MINOR: 1 finding (24).
- Scope: nothing in 17-32 falls outside the Final Exam study guide. Every item maps to topics 4a-4l, 2a or 6a-c. The polyatomic ions asked are all in the nine-ion list (sulfite, perchlorate, chlorite and nitrite appear only as distractors or in explanations). Mn and K are within elements 1-36. "Molecular formula" (lv 29) is conceptual only, and the lesson already notes that deriving it from a molar mass is excluded (6.1 exclusion).

## Findings

1. lv 30, "Molarity of 0.653 g NaOH in 350.0 mL of solution?", GRADER. Correct forms rejected: "4.66 x 10^-2", "4.66 × 10^-2", "4.66*10^-2", "4.66 x 10^−2", "4.66 x 10^–2" (all normalize to 4.66x10^-2 and fail `^0?\.0466(m|mnaoh)?$`), plus "0.0466 mol/L" and "0.0466 molar". This is the one typed answer in 17-32 where scientific notation is natural, and the new `norm` was built to keep that minus.
   Replace `re: '^0?\\.0466(m|mnaoh)?$'` with `re: '^(0?\\.0466|4\\.66[x*]10\\^-2)(m|molar|mol/l)?(naoh)?$'`. Still rejects 4.66 x 10^2, 4.66 x 10^-3, 0.0466 g, -0.0466 and 0.047.

2. lv 30, "Mass of glucose (180.16 g/mol), in g, for 500. mL of 0.200 M solution?", GRADER. Rejected: "18.0 grams", "18.0 g glucose", "18.0 g of glucose", "1.80 x 10^1" (pattern `^18\.0(g)?$`).
   Replace with `re: '^(18\\.0|1\\.80[x*]10\\^1)((g|grams?)(of)?(glucose|c6h12o6)?)?$'`. Still rejects 18, 180, 18.0 mol, 1.80 x 10^-1 and 18.02.

3. lv 32, "25.0 mL of 2.00 M NaCl is diluted to 100.0 mL. New molarity?", GRADER. Rejected: "0.500 M NaCl", "0.500 mol/L", "5.00 x 10^-1" (pattern `^0?\.500(m)?$`).
   Replace with `re: '^(0?\\.500|5\\.00[x*]10\\^-1)(m|molar|mol/l)?(nacl)?$'`. Still rejects 0.5, 0.0500, 5.00 x 10^1, -0.500 and 0.500 g.

4. lv 30, "Mass of NaCl, in g, for 150. mL of 0.855 M NaCl?", GRADER. Rejected: "7.50 grams", "7.50 g of NaCl" (pattern `^7\.50(g|gnacl)?$`).
   Replace with `re: '^7\\.50((g|grams?)(of)?(nacl)?)?$'`. Still rejects 7.5, 7.495, 0.750, 7.50 mol and -7.50.

5. lv 32, "Volume of 6.0 M HCl, in mL, needed to make 300. mL of 1.5 M HCl?", GRADER. Rejected: "75 milliliters", "75 mL of HCl", "75 ml HCl", "7.5 x 10^1", and "75. mL" (the game writes 250. and 300. with a trailing decimal; "75." alone is accepted only because the final period is stripped). The pattern is `^75(ml)?$`.
   Replace with `re: '^(75|7\\.5[x*]10\\^1)\\.?((ml|milliliters?|millilitres?)(of)?(hcl)?)?$'`. Still rejects 75.0, 7.5, 750, 75 L and -75.

6. lv 28, "Mass percent of V in V2O5? Number only.", GRADER. "56.02 percent" is rejected (`^56\.0[12]?%?$`). Level 36 accepts the word.
   Replace with `re: '^56\\.0[12]?(%|percent)?$'` (see also finding 24).

7. lv 28, "Mass percent of C in CH4, to two decimal places?", GRADER. "74.87 percent" is rejected.
   Replace `re: '^74\\.87%?$'` with `re: '^74\\.87(%|percent)?$'`.

8. lv 31, "15.0 g of NaCl in 135.0 g of water. % m/m?", GRADER. "10.0 percent" is rejected.
   Replace `re: '^10\\.0%?$'` with `re: '^10\\.0(%|percent)?$'`.

9. lv 31, "A 1.15 M NaBr solution has a density of 1.08 g/mL.", GRADER. "11.0 percent" is rejected.
   Replace `re: '^11\\.0%?$'` with `re: '^11\\.0(%|percent)?$'`.

10. lv 18, "How many valence electrons are in the carbonate ion, CO3^2-?", GRADER. Rejected: "24 electrons", "24 valence electrons", "24 e-", "twenty-four" (`^24$`). Level 5 accepts `(electrons?|e)` after a count.
    Replace with `re: '^(24|twentyfour)((valence)?electrons?|e)?$'`. Still rejects 22, 26, 240 and -24.

11. lv 19, "How many valence electrons are in SO4^2-?", GRADER. "32 electrons" and "32 valence electrons" are rejected.
    Replace `re: '^32$'` with `re: '^(32|thirtytwo)((valence)?electrons?|e)?$'`.

12. lv 19, "How many valence electrons are in CO2?", GRADER. "16 electrons" and "sixteen" are rejected.
    Replace `re: '^16$'` with `re: '^(16|sixteen)((valence)?electrons?|e)?$'`.

13. lv 20, "How many valence electrons are in NO2?", GRADER. "17 electrons" and "seventeen" are rejected.
    Replace `re: '^17$'` with `re: '^(17|seventeen)((valence)?electrons?|e)?$'`.

14. lv 20, "How many electrons surround S in SF6?", GRADER. "12 electrons" and "twelve" are rejected.
    Replace `re: '^12$'` with `re: '^(12|twelve)((valence)?electrons?|e)?$'`.

15. lv 20, "How many electrons surround P in PCl5?", GRADER. "10 electrons" and "ten" are rejected.
    Replace `re: '^10$'` with `re: '^(10|ten)((valence)?electrons?|e)?$'`.

16. lv 19, "How many electrons are in the Lewis structure of H2?", GRADER. "2 electrons" is rejected.
    Replace `re: '^(2|two)$'` (this question only) with `re: '^(2|two)((valence)?electrons?|e)?$'`.

17. lv 17, "How many bonds does carbon usually make in a neutral molecule?", GRADER. "4 bonds" and "four bonds" are rejected.
    Replace `re: '^(4|four)$'` (this question only) with `re: '^(4|four)(bonds?)?$'`.

18. lv 17, "How many bonds does sulfur usually make in a neutral molecule?", GRADER. "2 bonds" is rejected.
    Replace `re: '^(2|two)$'` (this question only) with `re: '^(2|two)(bonds?)?$'`.

19. lv 17, "How many dots surround Mg in the Lewis structure of the Mg^2+ ion?", GRADER. "0 dots" and "no dots" are rejected.
    Replace `re: '^(0|zero|none)$'` with `re: '^(0|zero|none|no)(dots?)?$'`. Still rejects 2 and 8.

20. lv 23, "How many lone pairs are on Cl in ClF3?", GRADER. "2 lone pairs" is rejected.
    Replace `re: '^(2|two)$'` (this question only) with `re: '^(2|two)(lonepairs?|lps?)?$'`.

21. lv 22, "Ideal bond angle of a tetrahedral molecule, in degrees?", GRADER. "109.5 deg" is rejected ("109.5°" and "109.5 degrees" pass).
    Replace `re: '^109\\.5(°|degrees?)?$'` with `re: '^109\\.5(°|degrees?|deg)?$'`.

22. lv 22, "Bond angle in a linear molecule, in degrees?", GRADER. "180 deg" is rejected.
    Replace `re: '^180(°|degrees?)?$'` with `re: '^180(°|degrees?|deg)?$'`.

23. lv 17, "How many dots go around B in the Lewis symbol of a boron atom?", LESSON. The explanation says "Dr. Meyers draws one pair and one single dot", and lesson-17 repeats it: "Dr. Meyers draws boron as one pair plus one single dot (2s^2 2p^1)." His Chapter 4 Part 2 worksheet KEY, #1 "boron atom" (page 1, rendered at 300 dpi) shows three separate single dots, left, top and right of B, with no pair. The keyed answer (3) stands. Only the description of his drawing is wrong, and a student who copies it would draw a paired boron on the exam.
    Explanation, replace with: `why: 'Boron is in group 3A, so 3 valence electrons. Dr. Meyers draws them as three single dots, one on each of three sides (Chapter 4 Part 2 worksheet key, #1).'`
    Lesson-17 (tools/exam3/lessons.html), replace the sentence with: `Dr. Meyers draws boron as three single dots, one on each of three sides (Chapter 4 Part 2 worksheet key, #1).`

24. lv 28, "Mass percent of V in V2O5? Number only.", MINOR. Because `[12]` is optional, "56.0" (3 sig figs) is accepted while "56" is rejected. Every other percent question in these levels grades the full answer (74.9, 10 and 11 are rejected), and the instructor key prints 56.02.
    If sig figs should be graded the same way here, replace with `re: '^56\\.0[12](%|percent)?$'`. This still accepts 56.01, which the explanation already allows.

Obstacles: none blocking. Not checked: the visual rendering of these levels, and video/lesson layout. Only the lesson text of 17-32 was read for errors.
