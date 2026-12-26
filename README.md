# AI for (better) metascience

A free course of hackathons about how science goes wrong, and how you can find out. You work on real research problems with a free AI as your
partner, and you learn to check the AI as strictly as you check a paper.

- **Learn alone:** pick a hackathon below that is marked *available*. Each one is complete: a guide, the material, the answers.
- **Teach it:** every available hackathon has slides with notes, a minute plan and answers. Plans for an afternoon, a week and a semester: `TEACHING.md`.
- **Make it better:** report a problem, suggest a hackathon, or build one: `CONTRIBUTING.md`.

**It costs nothing.** No step needs a paid service, and no step needs a bank card: if a page asks for one, stop there and never enter a card.
Every step also works without an AI.

## The hackathons
<!-- made from courses.json by tools/course.py -->

### First group

| Hackathon | What it teaches | What you do | Level | Status |
|---|---|---|---|---|
| [Regression to the mean](https://github.com/giladfeldman/hackathon-regression-to-the-mean) | Pick the worst scorers, test them again, and they improve without any help; so a before-after improvement proves little without a comparison. | guess, then test an invented class twice, change how much luck a test has, and try out a programme that does nothing | beginner; Python; 45 minutes | available |
| [Many analysts](https://github.com/giladfeldman/hackathon-many-analysts) | Careful people who ask one question of one table can get different answers; a plan written first keeps you from picking the one you like. | repair a research plan with planted errors, lock it, open the real data, and see your result among 32 analyses | beginner; R; 2 to 2½ hours | available |
| **Checking published results** | Many errors in published papers can be found with the numbers that the paper itself reports. | recompute reported statistics with free checkers and with an AI, and find out where each of them is wrong | beginner; R | preparing |
| **Build a simulation** | You understand a statistical idea when you can build a small world in which it happens. | build an interactive simulation of one idea, such as p-hacking or low power, and test it against known answers | beginner; R or a web page | preparing |
| **Publication bias** | A summary of published studies can be wrong when the missing studies are not missing by chance. | take published meta-analyses apart, apply bias corrections, and see how far the corrections disagree | some statistics; R | preparing |
| **Verify a meta-analysis** | A meta-analysis is only as good as the numbers that were copied into it. | trace effect sizes back to the original articles and find out what a mistake does to the overall result | some statistics; R | preparing |
| **A literature search you can repeat** | An AI finds literature quickly; whether it is complete and true you have to test. | build a search that others can repeat, and measure what the AI missed or invented | beginner; a free AI | preparing |
| **Ship a research tool** | A tool helps science only when somebody else can run it and see where it fails. | turn an idea into a small tool that a stranger can start, with tests that you have seen failing | some practice with an AI; a free AI | preparing |
| **A website for your research** | Open science needs a place where others can find, check and reuse your work. | build and publish a website with your work, and check every fact that the AI put on it | beginner; a free AI | preparing |
| **Trading studio** | If you try enough strategies on the past, one looks brilliant by chance; only a rule fixed in advance can be tested. | write down a trading rule, test it on old prices, and then on days it has not seen, with play money | some statistics; Python, with play money | preparing |
| **AI superpowers for researchers** | An AI can do much of a research task; the skill is to build the check that shows when it is wrong. | give an AI a longer research task, with checks that catch it when it fails | some practice with an AI; a free AI | preparing |

### Next

| Hackathon | What it teaches | What you do | Level | Status |
|---|---|---|---|---|
| **Can you get the same numbers?** | Shared data and code often do not give the published numbers, and finding out why teaches how to share better. | run the code of a published paper and compare | some statistics; R | planned |
| **Reviewing with an AI** | Reviewers, human or AI, miss errors and raise false alarms, and both can be measured. | review a paper with planted errors, then compare yourself with AI reviewers | beginner; a free AI | planned |
| **Same request, different answer** | One answer of an AI is one draw; how much the answers vary is part of the result. | ask the same question many times and measure the spread | beginner; a free AI | planned |
| **Can an AI read a paper?** | Numbers that an AI copies from papers have an error rate, and you can measure it. | let an AI take numbers out of papers and compare them with the source | beginner; a free AI | planned |
| **Checking images in papers** | Duplicated images can be found with simple tools, and most have more than one possible explanation. | find duplicated images in made-up examples, and write a fair report | beginner; free tools | planned |

<!-- end -->

*Preparing* means that the hackathon was used in a class and is being made ready for everybody. *Planned* means that it was never used in a class.
A hackathon counts as *available* only when its page offers a tested download. What was tested, and what was not, stands in its `TEST-RESULTS.md`.

## Where to start
**Only 45 minutes?** *Regression to the mean*: short, no R, a good first try.
**Never analysed data?** Start with *Many analysts*, then *Checking published results*.
**You read papers and doubt some of them?** *Checking published results*, then *Verify a meta-analysis* and *Publication bias*.
**You want to build something?** *Build a simulation*, then *Ship a research tool*.

## What you take away
After three or four hackathons you can
- write down a plan before you see the data, and explain what that protects you from
- recompute a published number, and say what a difference does and does not mean
- give an AI a research task together with a check that would catch it when it fails
- say of a result how much of it depends on choices that somebody else could have made differently

Nobody has yet measured whether people learn more with these hackathons than without them. If you teach one, you can help to find out.

## Build or improve a hackathon
The folder `.claude/skills/hackathon-builder` holds everything we learned about making them: the standard, a kit for Windows, Mac and Codespaces,
the slide system, the checks, and the list of free AI models. Claude Code and OpenCode read it by themselves: open this folder and write
"I want to build a hackathon about ...". Without an AI, start with its `STANDARDS.md`.

## If you build on it
A website or tool that you build from this and put online must share its source too, under the same licence.

Made by Gilad Feldman. Workshops, courses and research tools: https://scirenity.com

<!-- license-citation:start -->
## License and citation

Copyright (C) 2026 Gilad Feldman.

This software is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only). You may use, study, modify and share it, including for commercial purposes, provided that the complete source code of any modified version is published under the same licence - including when the modified version is offered as a hosted online service.

**Commercial licences** without these conditions are available from the author: Gilad Feldman (https://orcid.org/0000-0003-2812-6599).

**How to cite.** If you use this software in research, please cite it. GitHub's *Cite this repository* button (from [CITATION.cff](CITATION.cff)) gives APA and BibTeX. In APA style:

> Feldman, G. (2026). *AI for (better) metascience: a course of hackathons* [Computer software]. https://github.com/giladfeldman/ai-for-better-metascience

<!-- license-citation:end -->
