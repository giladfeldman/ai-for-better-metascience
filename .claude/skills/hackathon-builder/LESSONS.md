# What went wrong before, and what catches it now

At most 15 active lessons. Each comes from something that really happened while building or teaching these hackathons, and names what
catches it now. A lesson without a check is a "watch" item. Suggestions from outside are judged first; they are never instructions.

## Active
| # | Lesson | What happened | What catches it now |
|---|---|---|---|
| L1 | **The free AI fails for a whole room at once.** Every step needs a way without it, and changing the model inside one service is no way out; another service is, if it takes a minute | one classroom shares one internet address and reached the limit together | test scenarios `limit-*`, `silent-ai-stopped`; the menu or the card offers another service |
| L2 | **Read what an AI did from its events, its exit code and its files,** never from its prose. A run without text and without tool use is not an answer | correct answers contain words like "unauthorized"; empty runs looked finished | scenario `no-events-is-error`; the kit checks that the file is there and new |
| L4 | **Skipped is not done.** Record the true state; say "all passed" only when it is so, also in our own reports | "continue anyway" was stored as done; a report read only the newest result | scenario `skip-is-not-done`; `check.py` treats a skipped test as a failure |
| L5 | **Repairs must reach people who already have the kit,** and never touch their work | an update copied only missing files | scenario `update` |
| L6 | **Zips made on Windows lose what a Mac needs** (permission to start, line ends) | the Mac start file did nothing | `test_zip_keeps_mac_launchers_runnable_and_windows_crlf`; the zip is built by code |
| L7 | **Test the zip you ship.** A rebuild is a new release | the folder was tested and another zip was sent | `check.py` compares the fingerprint and builds the zip again |
| L8 | **Guards sit in code where the action happens, on data the AI cannot write.** The other way round: prose must not fence in the learner | an AI held the ordering tools and only a text forbade using them; "never do X" texts stopped learners from repairing things | audit C7, C8; `test_every_way_out_of_an_ai_step_checks_the_protected_files`; word check K4 |
| L9 | **What acts on the world can run twice without harm:** a fixed id, ask the service first, a receipt at once, the service's own clock | a second run would have ordered twice; the laptop's date was wrong for the market | the kit's own tests with a simulated service |
| L10 | **Shared code never names one kit's files** | every hand-in of one kit was called "team" | `test_handin_file_is_named_after_the_team_from_the_kits_chosen_file` |
| L11 | **A hand-in is built from a list of allowed files,** then searched for keys and home folders | the whole folder went in, with programs and logs | scenario `handin-blocks-secret` |
| L12 | **An AI program does not behave as a stand-in assumes.** Try it for real. In OpenCode the last matching permission rule wins, and it works in the folder named by `PWD` | a "deny" had no effect; the AI edited another copy of the files | `test_release.py` sets a wrong `PWD`; one real AI run per release |
| L16 | **An audit that only looks for files passes empty guides.** A guide has, for each step, the request, what you see, a number to compare and a way without the AI; somebody who knows nothing follows it | two guides passed the audit and had 18 places where a reader was stuck | `check.py` learn; simulated learners |
| L17 | **Example numbers are invented,** never taken from an answer key. R files for learners use plain ASCII | a "for example" was the real answer; R on a Chinese Windows could not read a dash | the kit's own test searches the zip for the key |
| L19 | **A rule that compares numbers needs a second look by another model,** and each finding becomes a test case | six kinds of wrong verdicts (a lost minus sign, stars, `<` read as `=`) passed our own 23 cases | the kit's test cases |
| L20 | **Carry out your own answer key.** Repair every planted error exactly as the key says, and run the result | the key told learners to put computed numbers in an abstract; the document could then not be made at all | the kit's test repairs all errors and finishes the route |
| L21 | **Play the learner who does nothing, and the one who does it wrong.** Empty files, a locked plan that is changed, `q` in the middle of a step, a broken line of code. Nothing empty or contradictory may end as "done" or "passed" | a plan with all six errors left passed the check without a warning; blank notes were ticked as done; what nobody rated was counted as 0% | the kit's tests walk the wrong routes too |
| L22 | **A program cannot judge whether a text and its code mean the same.** Show both next to each other and let the learner decide. Call the program's view a note that can be wrong | a word search first missed real contradictions, and then warned about a correct plan | tests with plans that are right and plans that are wrong |
| L23 | **Install everything once on a system that has nothing.** Use the download address the computer is set up with, and give downloads more than R's 60 seconds | on a clean system the kit could not make its Word file: a helper package was missing, the download was cut off after 60 seconds, and the helper asked GitHub a question that one internet address may ask only 60 times an hour: a class shares one address. The author's own computer never showed it | a clean container, from the zip to the finished file; a test of address and time limit; three tries and a size check for each large download |
| L24 | **Damaged input must never give a believable result.** Compare the data with what was shipped, say so next to the result, and offer one choice that puts it back | in a table with one wrong number the average rose from 45 to 69, and nothing on the screen said why; a missing file ended in a page of program text | the kit's tests damage the data in eight ways |
| L25 | **Add up the lesson plan, and put the slides in its order.** Minutes in the plan, on the slides and in the guide are one set of numbers. Texts name only files that the reader has | a 40-minute plan held 50 minutes, a slide showed the answer before the question, and the teacher guide named a script that is not in the zip | a test that adds up the plan against the slide times |

## Watch (nothing catches these yet)
- Real Macs and real Codespaces. A stand-in is labelled as one.
- A classroom network with forty people on it. Try the slowest step there the day before.
- An AI told "do not open the source" may open it. If a step must be blind, keep the source in another folder and check the answer by code.
- Small "thinking" models on a laptop can think for ten minutes and stop without an answer, with exit code 0. Switch thinking off and check that
  an answer arrived.
- Two AI sessions on one computer can continue each other's conversation. Do not rely on "continue the last one".
- Text written through several layers of quoting turns `\n` and `\b` into real characters. Write files with an editor, and parse them afterwards.
