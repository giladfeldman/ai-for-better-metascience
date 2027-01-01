# AI for (better) metascience

A free course of hackathons, still growing, about how science goes wrong, and how you can find out. You work on real research problems with a free AI as your
partner, and you learn to check the AI as strictly as you check a paper.

- **Learn alone:** pick a hackathon below that is marked *available*. Each one has a guide, the material and the answers. Six are ready today; the others follow.
- **Teach it:** every available hackathon has slides with notes, a minute plan and answers. Plans for a lesson, an afternoon and a week with what is ready, and for a semester once more is: `TEACHING.md`.
- **Make it better:** report a problem, suggest a hackathon, or build one: `CONTRIBUTING.md`.

**It costs nothing.** No step needs a paid service, and no step needs a bank card: if a page asks for one, stop there and never enter a card.
Every step also works without an AI; some steps need the free programs in the table, such as Python or R. The hackathons run on a Windows or Mac laptop; the table says which free programs each one needs.
The free AI models of OpenCode needed no account when we last looked (26 December 2026), and they have a daily limit; other free services ask for an e-mail address, a Google account or a phone number.

## The hackathons
<!-- made from courses.json by tools/course.py -->

### First group

| Hackathon | What it teaches | What you do | Level, programs, time | Status |
|---|---|---|---|---|
| [Regression to the mean](https://github.com/giladfeldman/hackathon-regression-to-the-mean) | Pick the worst scorers, test them again, and on average they improve without any help; so a before-after improvement proves little without a comparison. | guess, then test an invented class twice, change how much luck a test has, and try out a programme that does nothing | beginner; Python; 45 minutes | available |
| [Many analysts](https://github.com/giladfeldman/hackathon-many-analysts) | Careful people who ask one question of one table can get different answers; a plan that you write first and keep to stops you from picking the one you like. | repair a research plan with planted errors, lock it as a record for yourself, open the real data, and see your result among 32 analyses | beginner; R and Python; 2 to 2½ hours | available |
| [Error-checking](https://github.com/giladfeldman/hackathon-error-checking) | A flag, from a program or from an AI, is a question and not a verdict: look it up in the paper, and then say what it does to the claim. | hunt for planted errors, check a real paper with a program and an AI, compare a plan with its paper, and write a friendly question to the authors | beginner; Python; 1½ to 2 hours | available |
| [Publication bias](https://github.com/giladfeldman/hackathon-publication-bias) | An average over many honest studies can be far from the truth when studies with disappointing results are missing, and corrections for that disagree. | build invented literatures, filter them, analyse two real meta-analyses, and compare the corrections with preregistered studies | some statistics; Python; 75 minutes | available |
| [AI superpowers](https://github.com/giladfeldman/hackathon-ai-superpowers) | You learn how good an AI is only by trying it on jobs whose answer you already know, and by counting what it misses and what it wrongly reports. | give free AIs three jobs with planted errors, a list of DOIs, a website and a translation, and count | beginner; Python; 80 minutes | available |
| [Research website](https://github.com/giladfeldman/hackathon-research-website) | A page that tells people something about themselves makes claims: every number, every sentence and even an average needs a check before others see it. | test a page that turns answers into a profile, find its planted faults, repair it with an AI, and find out one visitor's score from averages | beginner; Python and Node.js; 90 minutes | available |
| **Build a simulation** | You understand a statistical idea when you can build a small world in which it happens. | build an interactive simulation of one idea, such as p-hacking or low power, and test it against known answers | beginner; R or a web page | preparing |
| **Verify a meta-analysis** | A meta-analysis is only as good as the numbers that were copied into it. | trace effect sizes back to the original articles and find out what a mistake does to the overall result | some statistics; R; first do *Error-checking* | preparing |
| **A literature search you can repeat** | An AI finds literature quickly; whether it is complete and true you have to test. | build a search that others can repeat, and measure what the AI missed or invented | beginner; a free AI | preparing |
| **Ship a research tool** | A tool helps science only when somebody else can run it and see where it fails. | turn an idea into a small tool that a stranger can start, with tests that you have seen failing | some practice with an AI; a free AI; first do *Build a simulation* | preparing |
| **Trading studio** | If you try enough strategies on the past, one looks brilliant by chance; a rule can only be tested on days that played no part in choosing it. | write down a trading rule, test it on old prices, and then on days it has not seen, with play money | some statistics; Python, with play money; first do *Many analysts* | preparing |

### Next

| Hackathon | What it teaches | What you do | Level, programs, time | Status |
|---|---|---|---|---|
| **Can you get the same numbers?** | Shared data and code often do not give the published numbers, and finding out why teaches how to share better. | run the code of a published paper and compare | some statistics; R; first do *Error-checking* | planned |
| **Reviewing with an AI** | Reviewers, human or AI, miss errors and raise false alarms, and both can be measured. | review a paper with planted errors, then compare yourself with AI reviewers | beginner; a free AI; first do *Many analysts* | planned |
| **Same request, different answer** | One answer of an AI is one draw; how much the answers vary is part of the result. | ask the same question many times and measure the spread | beginner; a free AI | planned |
| **Can an AI read a paper?** | Numbers that an AI copies from papers have an error rate, and you can measure it. | let an AI take numbers out of papers and compare them with the source | beginner; a free AI; first do *Error-checking* | planned |
| **Checking images in papers** | Duplicated images can be found with simple tools; why an image is there twice is a separate question, and it can be a harmless mistake. | find duplicated images in made-up examples, and write a fair report | beginner; free tools; first do *Error-checking* | planned |

<!-- end -->

*Preparing* means that the hackathon was used in a class and is being made ready for everybody. *Planned* means that it was never used in a class.
A hackathon counts as *available* only when its page offers a tested download. What was tested, and what was not, stands in its `TEST-RESULTS.md`:
in every hackathon the steps with an AI were tried on Windows only, not yet on a Mac. The times are estimates, without getting a free AI; only a class will show whether they hold.
*Tested* in the list of free AI models means that a model did at least one small step, not a whole hackathon. Models that
gave nothing within five minutes in a longer step are not offered.

## What you need to know before
*Regression to the mean*: what an average is. *Many analysts*: what an average and a 95% confidence interval are; it was made for students from the third year on.
*Error-checking*: what a t-test and a p value are, roughly. *Publication bias*: what a confidence interval and "p below .05" mean, roughly. *AI superpowers*: nothing about AI.
*Research website*: what an average and a standard deviation are.
No hackathon marked *beginner* asks you to write code.

## Where to start
**Only 45 minutes?** *Regression to the mean*: short, no R, a good first try.
**Never analysed data?** Start with *Many analysts*; then *Error-checking*.
**You read papers and doubt some of them?** *Error-checking*, then *Publication bias*; later *Verify a meta-analysis*.
**You want to know what an AI can do for you?** *AI superpowers*.
**You make pages or leaflets that tell people something about themselves?** *Research website*.
**You want to build something?** Later: *Build a simulation*, then *Ship a research tool*. Or build a hackathon: see below.

## What you take away
After the six hackathons that are ready you can
- write down a plan before you see the data, and explain what that protects you from
- recompute a published number, and say what a difference does and does not mean
- give an AI a research task together with a check that would catch it when it fails
- say of a result how much of it depends on choices that somebody else could have made differently

Nobody has yet measured whether people learn more with these hackathons than without them. If you teach one, you can help to find out.

## Build or improve a hackathon
The folder `.claude/skills/hackathon-builder` holds everything we learned about making them: the standard, a kit for Windows and Mac,
the slide system, the checks, and the list of free AI models. Claude Code reads it by itself: get a copy of this whole repository, open its top folder (not the builder folder inside it) and write
"I want to build a hackathon about ...". Another AI program? Ask it to read `.claude/skills/hackathon-builder/SKILL.md` first. Without an AI, start with its `STANDARDS.md`.

## If you build on it
Using the material, printing it and showing the slides asks nothing of you, and you may change it for yourself. If you share a changed version, or let
others use a changed version as a website or tool, it must share its source too, under the same licence (AGPL-3.0).

## Privacy
This page collects nothing. A hackathon kit asks once whether it may send us short messages about how it goes; without a yes nothing is sent to us. Whatever you answer,
it asks GitHub for the newest list of free AI models. Each kit explains this in its
`PRIVACY.md`. A free AI service sees what you write to it.

Made by Gilad Feldman. Workshops, courses and research tools: https://scirenity.com

<!-- license-citation:start -->
## License and citation

Copyright (C) 2026-2027 Gilad Feldman.

This software is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only). You may use, study, modify and share it, including for commercial purposes, provided that the complete source code of any modified version is published under the same licence - including when the modified version is offered as a hosted online service.

**Commercial licences** without these conditions are available from the author: Gilad Feldman (https://orcid.org/0000-0003-2812-6599).

**How to cite.** If you use this software in research, please cite it. GitHub's *Cite this repository* button (from [CITATION.cff](CITATION.cff)) gives APA and BibTeX. In APA style:

> Feldman, G. (2027). *AI for (better) metascience: a course of hackathons* (Version 1.1.0) [Computer software]. https://github.com/giladfeldman/ai-for-better-metascience

<!-- license-citation:end -->
