---
title: "Judge Interview Prep (updated Nov 27)"
---

# Judge interview prep

Judges want to know three things: did you do this, do you understand it, and is it right. At the top-award level they also probe **what is new** and **whether you can defend every choice without notes**. Practice these out loud with each other, a teacher, and someone outside STEM. Write your own answers; AI may play the judge for practice, but the answers must come from you.

## The 60-second pitch (write it yourselves)

Cover: the problem (small ocean sensors need power), what you asked this year, how you tested it (verified simulator + bench rig + real buoy), the main finding with one number, and why it matters. Time it.

## Questions to be ready for

**Continuation and honesty**

1. What's new this year compared with last year's project?
2. Last year you reported 3.47× more energy for the double pendulum. Why doesn't that hold this year? Which result do you trust, and why?
3. A patent claims a double pendulum beats a single one of the same weight and arm length. How does your test differ, and what did you find?
4. Why is pinning the elbow a fairer control than building a separate single pendulum?

**Physics and engineering**

5. Derive the equation of motion for the upper link. Where do the buoy's heave, surge and pitch enter?
6. Why does the generator see the *relative* speed between the arm and the hull?
7. Why does the diode drop matter so much at milliwatt power levels?
8. What does the active converter do physically that a resistor can't? What does it cost?
9. Why does a 1 m buoy barely move in 10-second swell? What sets its natural period?
10. When does the second joint help (regime map), and why only when the arms whirl?

**Simulation and verification**

11. How do you know the simulator is right? Name three independent checks (energy audit, normal modes, hydrostatics, long-wave limit).
12. What is a boundary-element method? What are added mass and radiation damping?
13. Why linear wave theory, and where does it break? (Steepness limit, large pitch.)
14. What's a locked test set, and why does it matter?
15. Why did you throw out the steepest sea states? Show the run before and after.

**Experiments and statistics**

16. Why paired comparisons? Why Wilcoxon instead of Welch's t-test? What's the Holm correction for?
17. Why is R² not enough to show your model matches the rig? What's Lin's CCC / Bland–Altman?
18. How did the field test keep double vs single fair when the waves keep changing? (Alternating blocks.)
19. How did you get wave height from a buoy that is itself moving?
20. Did any measurement disagree with the model? What did you do about it?
21. How much power does your controller use, and how did you measure it?

**Limitations and big picture**

22. Your model is 2-D. How did you check that the real waves came mostly from one direction?
23. Your rig can't reproduce full-scale buoy motion. What does the rig prove, and what doesn't it?
24. How does your power compare with published pendulum buoys (e.g. PNNL's Arctic buoy, UPC's drifter)?
25. What would this mean for a real ocean sensor? What would you do with another year?

**Integrity**

26. How did you use AI, and which parts did you do yourselves? (Have your AI log ready.)
27. Who helped you, and with what? (Match Form 2A.)

## Practice schedule

| When | Who judges | Focus |
|---|---|---|
| 3 weeks before the fair | Each other | Pitch timing, basic questions |
| 2 weeks before | A teacher | Physics and statistics questions |
| 1 week before | Someone outside STEM | Explaining it simply |
| 3 days before | Claude as a hostile judge (log it) | Questions 2, 3, 10, 17, 23 especially |
