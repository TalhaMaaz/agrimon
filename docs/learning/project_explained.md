---
type: learning
status: current (2026-12-14)
tags: [overview, module-a, experiments, presentation]
---

> Saved from the chat on 2026-12-12 so a chat summary cannot lose it. This is the up-to-date, start-to-finish explanation: data, cleaning, splits, baselines, scoring, experiments and the papers behind each choice. The plan itself is in [experiment_protocol.md](../design/experiment_protocol.md); the sources are in [literature_round3.md](../research/literature_round3.md). Earlier chat answers are kept in [chat_answers.md](chat_answers.md).

# AgriMon, from the beginning, in simple words

How to read this:
- Each part says **what we do** first, then **why**, then **what question it answers**.
- Papers appear as **Paper says → We learn → We adopt**.
- Each part ends with **"What you can say in the presentation"**.
- Numbers are real (from our data or the papers) unless marked as an example.

---

## Part 0. The whole project in one breath

- **Goal:** a web map that shows, for every field, *is it sugarcane?*, *is it healthy?*, and roughly *how much will it yield?*
- **Stage 1 (now):** build it on free US data, in Louisiana.
- **Stage 2 (end of the FYP):** adapt it to Pakistan.
- **Three modules:**
  - **Module A:** crop type. This is what we're working on now.
  - **Module B:** crop health.
  - **Module C:** yield.
- **This semester:** Module A **baselines** only. Deep models come next semester.

Caveman version: *Satellite takes photos of farms every 5 days. We teach a computer to look at a field's photos across a year and say "this is sugarcane". Then we test, honestly, whether it really learned.*

---

## Part 0b. Where we are now (2026-12-14)

- **Done:** data grabbed and cleaned, the plan approved, and the first two experiments.
- **E1, which simple model is best:** LightGBM. Macro F1 **0.768** (all 8 crops counted equally), cane F1 **0.971**, on areas the model never saw. It clearly beats the expert phenology rule (+0.47) and logistic regression (+0.04). Details: [e1_results.md](../research/e1_results.md); how it all works: [training_handbook.html](training_handbook.html).
- **E7, where it fails:** fields with mixed labels (low purity) and small fields. Under 2 ha: macro F1 0.65, cane F1 0.91. This matters for Pakistan, where fields are small. Details: [e7_errors.md](../research/e7_errors.md).
- **Running on the lab PC (about a day):** E4 (is our test honest?), E3 (a new parish), E5 (can the confidence be trusted?), E2 (next years), E8 (other cleaning settings).
- **Blocked:** E6 needs a NASS Quick Stats key.
- **Next:** write up E2–E8, then put LightGBM's predictions on the web map, then Module B.
- One-page overview of every part: [project_map.md](../project_map.md).

Caveman version: *The computer learned to spot sugarcane very well (97 %). It struggles with rare crops, tiny fields and fields whose label is mixed. Now we are checking that this holds next year, in a new place, and with other settings.*

---

## Part 1. Grabbing the data

### 1.1 Where and when

**What:** two Louisiana parishes, Iberia and Pointe Coupee, for 8 years (2018–2025): 11,210 fields (Iberia 5,632, Pointe Coupee 5,578).

**Why:**
- Louisiana grows a lot of sugarcane, the crop the long-term startup idea is about.
- The US gives free field outlines, free crop labels and free satellite images. Pakistan doesn't have open field outlines or labels.
- So we build and test the whole system where the data exists, then carry the method over.

**Question it answers:** can the full system be built and evaluated end to end on open data? (Objective O1.)

### 1.2 The three ingredients

**1. CSB (Crop Sequence Boundaries), from USDA.** The *map of fields*.
- Each field is a polygon.
- For each year it says what crop covered most of that field.
- **It's both our map and our answer key.**
- Our release (2018–2025) has **one outline per field for all 8 years**. That fact changed our table design (Part 2).

**2. CDL (Cropland Data Layer), from USDA.** A *crop map*: every 30 m square of the US gets a crop code each year. CSB's labels were made from it. We use it to grade how trustworthy each field's label is (label purity, Part 3).

> **Paper says** (NASS's own CDL metadata, recorded in our hypothesis H-24): CDL sugarcane in Louisiana is about 94–97 % correct per pixel, checked against farmer-reported data.
> **Paper says** (Di Tommaso et al. 2024, *Earth System Science Data*): citing the same CDL metadata, Louisiana sugarcane precision and recall are above 93 % for 2019–2022.
> **We learn:** CDL is good for sugarcane in Louisiana. But it isn't perfect, and it's built by a computer, not checked on the ground.
> **We adopt:** CDL-based labels for training, a purity check before training, and honesty that "our accuracy" really means "agreement with CDL" (Part 7, E6).

**3. Sentinel-2.** The *photos*.
- European satellites photograph each place every few days.
- Each photo measures 10 colours of light, including invisible ones (near-infrared, red-edge, short-wave infrared). Plants reflect these in telling ways.
- Each photo also comes with a cloud label per pixel (SCL).
- Pixels are 10 m (some bands 20 m).
- Images come in fixed squares called **tiles** (about 110 × 110 km). Our fields sit in 3 tiles: 15RWP, 15RXP and 15RXQ.

### 1.3 What the pipeline does, in caveman steps

1. **Load the field outlines.** Fix the 201 broken ones (lines that cross themselves). Convert them to the satellite's map coordinates. Two maps using different coordinate systems would put fields in the wrong place.
2. **Make a pixel list, once.**
   - For every field, list every 10 m pixel whose **centre** is inside it: **9,155,433 pixels**.
   - For each pixel, store its distance to the field edge.
   - The satellite grid never moves, so this list works for all 8 years.
3. **List every photo** of our tiles for 2018–2025: **2,908 images**. When ESA has published the same photo twice (reprocessed), keep the newest version.
4. **For each photo, read only the pixels inside fields.** Never the whole photo: the biggest tile reads about 12 % of its area.
5. **Store every in-field pixel on every photo** with its 10 colours and cloud label: **5.19 billion rows, 104.7 GB**.

**Run:** on the lab PC on 27 November, **3 h 16 min, 0 failures**.

### 1.4 The big decisions in grabbing, and why

**Decision A: store everything, clouds included, decide later** (your decision, 15 November).
- *What:* no filtering while downloading. Every pixel is kept with its cloud label.
- *Why:* cloud rules, edge rules and label rules are guesses until tested. If we filtered while downloading, every change of mind would mean downloading again. Now a change is just a new query on stored data.
- *Question it answers:* lets us test whether results depend on our cleaning choices (experiment E8).

**Decision B: keep pixels, not just field averages.**
- *What:* individual pixels are stored, not one number per field.
- *Why:* the main deep model, PSE-TAE, learns from *sets of pixels*, and Module B needs to see a sick corner *inside* a field.

> **Paper says** (Garnot et al. 2020, PSE-TAE, read in full): their model on pixel sets scored 94.2 % overall accuracy and 50.9 mIoU, against Random Forest on field summaries at 91.6 % and 32.5.
> **We learn:** pixel-level detail pays, especially for harder classes.
> **We adopt:** a pixel-level store, so the main model is possible later.

**Decision C: the pixel-centre rule.** A pixel belongs to a field only if its centre is inside. So no pixel belongs to two fields, and fewer road pixels sneak in.

**Decision D: store each pixel's distance to the edge.**
- *Why:* field outlines are drawn by a computer from 30 m data, so they're off by 10–30 m. Edge pixels mix field, road and neighbour.
- We decide later how far inside a pixel must be. 20 m is proposed; 68.5 % of pixels qualify.

**Decision E: switch from Microsoft's Planetary Computer to Google Earth Engine.**
- *Why:* we measured the campus network.

| Destination | Speed from campus |
|---|---|
| Microsoft storage | 0.27–0.45 MB/s |
| Amazon | 0.07 MB/s |
| Google storage | 7.5 MB/s |
| Earth Engine | about 30 MB/s |

- *The catch:* Earth Engine is free only for noncommercial use. Fine for the university, not for a future company. This is recorded.

### 1.5 How we know the grabbed data is right

- **Same answer as an independent script:** for one tile-year, all 159,579 rows matched an earlier, separately written test script exactly.
- **Two providers agree:** on 8 sample fields, where both held the same version of a photo (81 dates), Earth Engine and Microsoft agreed on **99.2 %** of rows. Every difference was a very dark pixel that Earth Engine rounds up to 0.
- **7 automatic tests** check the tricky rules: pixel-centre, edge distance, duplicate photos, number overflow, read windows, cloud counting.
- **An 8-field walkthrough notebook** rebuilt a photo from stored pixels by eye.

**What you can say in the presentation:**
- "We built a reproducible, resumable pipeline that stores every in-field pixel of every Sentinel-2 image for 11,210 fields over 8 years."
- "We verified it three ways: against an independent script, against a second data provider, and with unit tests."
- "We kept the raw pixels so every cleaning choice can be tested rather than assumed."

---

## Part 2. What the data looks like

### 2.1 Seven tables, like a shop's database

- **`pixel_store`** is the giant one: one row per pixel per photo, holding 10 colour values and a cloud label. It's like a shop's "sales" table.
- The small tables describe things once:
  - `pixel_index`: which field each pixel belongs to, where it sits, its edge distance;
  - `passes`: which date each photo was taken;
  - `fields`: one row per field per year, with the crop label;
  - `field_outlines`: one outline per field;
  - `tiles`: where each tile's grid starts;
  - `pass_fields`: how cloudy each field was on each photo.
- This shape is called a **star schema**.
- *Why:* the field number, date and label aren't copied onto 5 billion rows. That saves around 20 GB, and a label change touches one small table instead of billions of rows.

### 2.2 Facts about our data (all measured)

**Labels are very unbalanced:**

| Class | Share of field-years |
|---|---|
| sugarcane | 62.0 % |
| soybeans | 15.7 % |
| fallow | 10.0 % |
| other | 3.9 % |
| pasture | 3.6 % |
| aquaculture | 2.0 % |
| corn | 1.8 % |
| rice | 1.1 % |

A lazy computer saying "always sugarcane" would be right 62 % of the time. Remember this; it matters a lot later.

**The two parishes grow different things:**
- Corn: 11 field-years in Iberia, 1,609 in Pointe Coupee.
- Soybeans: 1,433 against 12,636.
- Fallow: 7,418 against 1,544.

**Crops repeat:**
- 61.7 % of field-years have the same crop as the year before.
- Cane stays cane 76 % of the time.
- Fallow becomes cane 88 % of the time. This is the cane cycle: plant, cut for 2–3 more years (ratoons), rest (fallow), replant.

**Neighbours look alike:**

| Distance between two fields | Chance they grow the same crop |
|---|---|
| under 0.5 km | 65 % |
| 1–2 km | 57 % |
| 5–7.5 km | 52 % |
| from 7.5 km | about 50 % (levels off) |

**Clouds are manageable:**
- Each field-year has 30–43 clear dates (median, depending on year and tile).
- 2023 has the fewest; 2025 the most, because a third satellite, Sentinel-2C, joined.
- No field-year has fewer than 10.

**Something odd in 2024:** "pasture" and "other" roughly double and rice drops. It might be real, or a change in how CDL was made. We'll watch for it in the error analysis.

**What you can say in the presentation:**
- "The class imbalance, the parish differences and the strong neighbour similarity aren't just facts. Each one directly shaped how we evaluate."

---

## Part 3. From the big data to model food: cleaning and features

### 3.1 What we do

One row per field-year, made in the steps below. The cleaning steps are C1–C8 in the protocol.

**C1. Label purity.**
- For each field and year, look up CDL at every pixel. Purity = share of pixels where CDL agrees with the field's label.
- Example: 430 of 481 pixels say cane → purity 0.89.
- Low-purity fields are removed **from training**.

**C2. Crop-sequence flag.** Flag weird histories like cane → rice → cane. Count them first, then decide.

**C3. Edge.** Use pixels at least 20 m inside the field (proposed). The 42 fields with no such pixel fall back to 10 m.

**C4. Clouds.** Use pixels whose cloud label says clear: vegetation, bare soil, water or unclassified (SCL 4–7).

**C5. Impossible values.** Drop reflectance at or below 0, or above 10,000.

**C6. Mostly cloudy dates.** Skip a field's date if less than half the field is clear (to be decided from data). The "clear" part of a mostly cloudy field is often hazy.

**C7. Odd photos.** Inspect the 5 Sentinel-2C photos with a strange processing version (99.05).

**C8. Too few real observations.** Drop field-years with too few real data points.

**Features (what the model sees):**
- On each date, take the **median** of each colour over the clean pixels. Add three indices: NDVI (greenness), NDWI (water) and one red-edge index.
- Put the year on a fixed calendar of **37 ten-day slots**. Empty slots are filled by drawing a straight line between neighbouring real values.
- Result: **481 numbers per field-year** (37 × 13). The table is about 173 MB.

### 3.2 Why

- **Purity:** CSB's label is the crop covering *most* of a field, and "most" can mean 40 %. Mixed fields teach the model wrong things.

> **Paper says** (Pelletier et al. 2017, *Remote Sensing*): Random Forest tolerates low levels of wrong labels, roughly up to 25–30 % random noise, before accuracy falls. Wrong labels also distort the test scores themselves.
> **We learn:** some label noise is survivable in training, but it fools the scoring.
> **We adopt:** clean the training data, and score the test set three ways (Part 6.3), so the noise can't hide.

- **Edges:** the outlines are imprecise, so edge pixels are mixtures.
- **Medians:** robust. One hazy pixel barely moves a median.
- **Fixed calendar:** Random Forest and LightGBM need every example to have the same columns. Different fields have different numbers of clear dates; slots fix that.
- **Calendar year:** a label covers January to December.

> **Sources say** (American Sugar Cane League; handbook and LSU AgCenter pages, found by web search): Louisiana cane is planted in August–September and harvested from about October to early January. One planting gives the first crop plus 2–3 ratoon crops.
> **We learn:** the calendar year holds the growing season and most of the harvest. Cane is not a neat annual crop.
> **We adopt:** calendar-year windows, and we state honestly that this simplifies a multi-year crop (hypothesis H-20).

### 3.3 What questions it answers

- "Are your labels trustworthy?" Purity measures it, field by field.
- "What does the model actually see?" 481 numbers describing the field's year.
- "Did cleaning make your results look better than they are?" Each cleaning step records how many fields it removed per class, and test scores include the uncleaned fields.

**What you can say in the presentation:**
- "We separate *cleaning training data*, which helps the model learn, from *cleaning test data*, which would flatter the score. We clean the first and report the second honestly."

---

## Part 4. Splitting the data: the most important design choice

### 4.1 What we do

**Spatial blocks:**
- Cut the map into squares 10 km wide; each field belongs to its square. That gives **43 squares** with fields.
- Group the squares into **5 folds**, so each fold has a similar mix of crops.
- Train on 4 folds and test on the 5th. Repeat 5 times, so every field is tested exactly once, by a model that never saw its neighbourhood.
- **All 8 years of a field stay in the same fold.**
- Inside the training folds, one fold is set aside for **tuning** settings. The test fold is never used for any choice.

### 4.2 Why, in caveman words

- **Neighbours are copies.** Neighbouring fields share soil, weather and often the same farmer, so they look alike (65 % same crop under 0.5 km). Mix them randomly into train and test, and the computer "passes the exam" by recognising neighbours, not by understanding crops. It's like a student who memorised last year's paper.
- **Same field, different year = cheating.** Field 8,112 in 2019 in training and in 2020 in testing: the computer recognises that exact patch of ground (its soil colour, its shape). So a field's 8 years must stay together.

> **Paper says** (Roberts et al. 2017, *Ecography*): when data has structure in space or time, blocked cross-validation is nearly always more appropriate than random. Use blocks whenever such structure exists.
> **We learn:** random splits are wrong for map data.
> **We adopt:** spatial blocks, with all years of a field together.

> **Paper says** (Karasiak et al. 2022, *Machine Learning*): in remote-sensing classification, ignoring spatial dependence between training and test sets overestimates accuracy. Their earlier study found the overestimate could reach 0.4 in overall accuracy.
> **We learn:** the error can be huge, not a small correction.
> **We adopt:** blocks, plus experiment E4, which measures the size of this error on *our* data.

> **Paper says** (Ploton et al. 2020, *Nature Communications*): a forest-biomass map that looked good under random validation had almost no predictive power under spatial validation.
> **We learn:** a "great model" can be an illusion of the split.
> **We adopt:** the same caution; a strong example for the presentation.

> **Paper says** (Wadoux et al. 2021, *Ecological Modelling*): the opposite view. Spatial cross-validation has no theoretical basis for estimating map accuracy; probability sampling is better. Later papers dispute this.
> **We learn:** the debate exists. Their point is about the accuracy of a map over the *same* area.
> **We adopt:** we cite it for balance and explain the difference. Our question is *how well does it work on new areas and years*, which is what blocks measure. Also, we have labels for every field, so each held-out block is tested completely, not sampled.

### 4.3 Why 10 km blocks

- Our own measurement: crop similarity between fields falls until about 7.5 km, then stops falling. A 10 km block keeps most look-alike neighbours together.
- Count check: 10 km gives 43 blocks, enough for 5 folds of 8–9 blocks each. Rare crops still appear in many blocks: rice in 19, corn in 15.
- **Still to check:** that measurement uses labels. Once features exist, we measure whether the *images* stay similar beyond 10 km. If they do, we use 20 km blocks or leave gaps between training and test blocks. Experiment E8 also compares 5 km with 10 km.

### 4.4 What questions it answers

- "Will it work on fields it has never seen?" That's the main score.
- "How do you know you're not overfitting to neighbours?" Blocks, plus E4.

**What you can say in the presentation:**
- "Our split is designed from our own data: we measured how far crop similarity reaches and chose the block size from that, instead of a guess."

---

## Part 5. The baseline models

### 5.1 What we train (decided with you)

| Model | Caveman explanation |
|---|---|
| **Majority class** | "Always say sugarcane." The no-brain floor. |
| **Phenology rule** | A tiny decision tree (at most 3 questions) on 5 greenness facts: how long green, when it peaks, when it drops. Like a farmer's rule of thumb. |
| **Logistic regression** | Draws straight lines between crops using the 481 numbers. The simplest real machine-learning model. |
| **Random Forest** | 500 decision trees, each trained on a random sample of fields and numbers; they vote. |
| **LightGBM** | Trees built one after another, each fixing the previous one's mistakes. |
| *Pixel Random Forest with a vote (optional)* | Classify individual pixels, then let each field's pixels vote. |

### 5.2 Why each one

- **Majority:** proves any real model actually learned something. With 62 % cane, a high accuracy alone means nothing.
- **Phenology rule:** answers "do you even need machine learning?" If Random Forest clearly beats a rule built on crop knowledge, ML has earned its place. It's also fully explainable.
- **Logistic regression:** shows how much the cleverer, non-linear tree models really add.
- **Random Forest:**

> **Paper says** (Pelletier et al. 2019, TempCNN, read in full): their Random Forest baseline scored 90.02 % overall accuracy against TempCNN's 93.42 % (a recurrent network got 92.18 %).
> **Paper says** (Garnot et al. 2020): Random Forest on field statistics scored 91.6 % overall accuracy and 32.5 mIoU.
> **Paper says** (BreizhCrops benchmark, results table): Random Forest 0.78 overall accuracy and 0.54 average accuracy, against the best model (a Transformer) at 0.81 and 0.59.
> **Paper says** (Som-ard et al. 2021, a review of 52 sugarcane mapping papers, read in part): Random Forest is the most-used method, and almost all methods passed 80 % accuracy, sometimes 90 %.
> **We learn:** Random Forest is the standard baseline everyone compares against. High overall accuracy is normal in this field. And the gap to deep models is a few points in accuracy but much larger on hard classes (32.5 against 50.9 mIoU).
> **We adopt:** Random Forest as the main baseline, and macro F1 (Part 6), not accuracy alone.

- **LightGBM:** usually somewhat stronger than Random Forest on tables. **Honest note:** I found no direct study of LightGBM for Sentinel-2 crop types. It's included on general grounds, as a strong standard tabular model, and that's how you should present it.

### 5.3 How they're trained

- All models get **identical rows and identical folds**.
- **Class weights:** rare crops count more, so the model can't win by saying "cane" all the time.
- **Same tuning budget for every model:** 20 random setting combinations, chosen on the tuning fold. A fair race.
- **Fixed random seeds,** recorded, so every run can be repeated exactly.

### 5.4 Considered and left out

- **"Last year's label"** (copy last year's crop): proposed by me, left out by your choice. The error analysis splits "changed" and "unchanged" fields, which shows much of the same thing.
- **XGBoost, CatBoost, SVM:** they add no new question.
- **Image CNNs:** they need the land around fields, which we didn't store.

**What you can say in the presentation:**
- "Our baselines climb a ladder: no skill, then rules, then linear, then trees. Each step answers one question, and all get the same data, folds and tuning budget."

---

## Part 6. How we score

### 6.1 What we measure

- **Macro F1 (main number):** F1 per crop, then the average. Rice counts as much as cane.
  - F1 in caveman terms: did you catch the real cane fields (recall), and when you said cane, were you right (precision)? F1 blends both.
- **Per-crop F1 and a confusion matrix:** which crops get mixed up with which.
- **Cane vs non-cane F1:** merge the 7 non-cane predictions into one. This is the sugar mill's number.
- **Overall accuracy, two ways:** per field, and weighted by acres. Mills care about acres.
- **Coverage:** what share of fields actually get a prediction after cleaning.

### 6.2 How sure we are

- Each score has a mean ± spread over the 5 folds.
- **A 95 % range** comes from resampling whole blocks 1,000 times (a block bootstrap).
- **Comparing two models:** compute the difference fold by fold. Model A beats model B only if the range of the difference excludes zero.

> **Paper says** (Olofsson et al. 2014, *Remote Sensing of Environment*, the standard good-practice guide): report confidence intervals, report area-based accuracy, and assess the errors in the reference labels themselves.
> **We learn:** a single number isn't a result.
> **We adopt:** intervals, acre-weighted accuracy, and an honest statement that CDL has errors.

> **Paper says** (Foody 2004, *Photogrammetric Engineering & Remote Sensing*): comparing classifiers needs a proper statistical test (the paper is associated with the McNemar test).
> **We learn:** "84 against 83" means nothing without a test.
> **We adopt:** a test, but adjusted. McNemar assumes the test fields are independent, and ours aren't (neighbours). So the main comparison uses the block bootstrap, with McNemar only as a secondary check.

### 6.3 What's in the test set: three views

| View | Contains | Why |
|---|---|---|
| **All** | every test field-year | what a real map faces |
| **Clean** | only purity-passing fields | comparable with papers that clean their tests |
| **By purity band** | all, split into purity groups | shows how label mixing affects the score |

**What you can say in the presentation:**
- "We never report a number without its uncertainty, and we compare models with a test that respects spatial correlation."

---

## Part 7. The experiments (E1–E8)

**E1. Main comparison.**
- *What:* all baselines on the 5 block folds, all years.
- *Answers:* RQ1, *how well can open Sentinel-2 classify crops here?*, and RQ2, *which model family is best, and are the differences real?*
- *Also:* **feature importance**. Shuffle one month's or one colour's data and see how much the score drops. That shows *which months and colours matter*. It's a sanity check: cane should be recognised by its long green season.

**E2. New years.**
- *What:*
  - (a) train on 2018–2023, test the **same fields** in 2024–2025. This is the real product case: a mill's own fields next season.
  - (b) test **new blocks in new years**, the strictest version.
- *Answers:* RQ3, does it survive a year with different weather?
- *Watch out:* 2025 has the extra satellite, and 2024 has the odd class counts. Both are noted when reading results.

**E3. New region (parish swap).**
- *What:* train on Iberia and test on Pointe Coupee, then the reverse.
- *Answers:* RQ4, does it work somewhere new? This is the dress rehearsal for Pakistan.
- *Design detail:* Iberia has only 11 corn field-years, so a model trained there can't learn corn. We report cane vs non-cane, plus per-crop scores only for crops with at least 100 examples on both sides. Low corn scores are explained as a data limit, not a model failure.

> **Paper says** (Muqaddas et al. 2024, Punjab sugarcane, read in part): F1 about 0.99 when training and test came from the same districts, and 0.9 on separate districts.
> **Paper says** (Som-ard et al. 2021): transferring sugarcane methods to other places and seasons "remains an unsolved issue".
> **We learn:** new-place scores are lower and are the honest ones. Transfer is the open research problem.
> **We adopt:** the parish swap as its own experiment, and our Stage 2 story: we measure transfer before going to Pakistan.

**E4. How much would a careless split lie?**
- *What:* the same Random Forest trained once with a **random** split instead of blocks.
- *Answers:* RQ5, how much a random split would overstate the score on our data.
- *Why:* turns Karasiak's and Ploton's warnings into *our own number*. Excellent evidence for the presentation.

**E5. Can we trust the confidence?**
- *What:* a reliability plot. Group predictions by how sure the model was, for example all the "80 % sure" ones, and check that about 80 % of them were right. If not, recalibrate on the tuning fold.
- *Answers:* RQ6. The product requirement R-F-02 asks for a confidence value per field, and the map hides low-confidence fields.

> **Paper says** (Niculescu-Mizil & Caruana 2005, ICML): Random Forests and boosted trees give badly calibrated probabilities as they come, and among the best after calibration.
> **We learn:** raw confidence can't be trusted.
> **We adopt:** a calibration check and a fix.

**E6. Check against something that isn't CDL.**
- *What:*
  - (a) total predicted cane acres per parish and year against NASS's official harvested acres;
  - (b) agreement with Di Tommaso's 10 m sugarcane map for 2019–2022.
- *Answers:* RQ7. Our labels and test answers both come from CDL, so a high score means "agrees with CDL". This brings in outside evidence.

> **Paper says** (Di Tommaso et al. 2024): they validated their own map against government area statistics. Their map agrees with CDL in the US at F1 0.84. It's a 4-year "stable sugarcane" product, not per year.
> **We learn:** comparing with official statistics is accepted practice. Their map can be used as a multi-year comparison only.
> **We adopt:** both checks.
>
> Still open: whether yearly NASS parish acreage exists (needs a free API key from you), and the licence of Di Tommaso's dataset.

**E7. Where does it fail?**
- *What:* break errors down by:
  - crop;
  - field size;
  - purity;
  - number of real (not filled-in) observations;
  - year (2023, the cloudiest);
  - tile and parish;
  - **changed against unchanged** crop since last year;
  - fields with only edge pixels.
- *Answers:* RQ8. It turns "84 %" into "it fails on small mixed fields in cloudy years". You can explain that in the presentation and fix it later.

**E8. Does it depend on our choices?**
- *What:* change one setting at a time and rerun Random Forest:
  - purity cut-off: looser and stricter;
  - edge distance: 10, 20, 30 m;
  - minimum clear share: 0.3, 0.5, 0.7;
  - block size: 5 against 10 km.
- *Answers:* RQ9. If results barely change, no single arbitrary number is holding them up. This is only possible because we stored everything (Decision A).

**Optional E9. Early season.**
- *What:* use the data only up to June, August or October.
- *Answers:* how early the map is useful.

> **Paper says** (Rußwurm et al. 2023, *ISPRS Journal*): a deep model can learn *when* it has seen enough of the season to classify early.
> **We adopt:** the reference, for later.

**What you can say in the presentation:**
- "Every experiment answers a named question, and the questions come from our requirements, not from what made results look good."

---

## Part 8. Written down before running

We recorded our expectations in advance. That's a mark of honest research: no moving the goalposts.

1. Random Forest and LightGBM beat logistic regression. All three beat the phenology rule, which beats the majority on macro F1.
2. Cane vs non-cane is high, as the literature suggests (over 0.8–0.9). Macro F1 is much lower, dragged down by rare crops.
3. The random split (E4) scores higher than blocks.
4. The parish swap (E3) scores lower than E1, especially for crops rare in the training parish.
5. Raw Random Forest confidence is poorly calibrated.

---

## Part 9. After this semester: deep models

Same data, same folds, same metrics. The ladder:

| Model | Idea | Key evidence |
|---|---|---|
| MLP | the simplest neural net, on the same 481 numbers | separates "neural net against trees" from "time-aware against not" |
| TempCNN | slides a pattern-finder along the season | Pelletier 2019: 93.42 against Random Forest's 90.02 |
| LSTM | reads the season step by step, in order | Pelletier 2019: recurrent network 92.18 |
| Transformer | "attention": looks at all dates and picks the important ones | BreizhCrops: best model, 0.81 against Random Forest's 0.78 |
| **PSE-TAE (main)** | learns from **sets of individual pixels** plus attention over time | Garnot 2020: 94.2 / 50.9 mIoU against Random Forest's 91.6 / 32.5 |

- The first four use the same ~173 MB table as the baselines.
- PSE-TAE needs a pixel-set export of about 4–17 GB. That's the reason we stored pixels.
- Later, for Pakistan: Meyer & Pebesma 2021 (*Methods in Ecology and Evolution*) show how to map the **area of applicability**, the places similar enough to the training data that the model's error still holds. That's exactly the question "can a Louisiana model be trusted in Punjab?"

---

## Part 10. Honest limits (say these yourself before an examiner does)

1. **Labels come from CDL, a computer-made map.** We measure agreement with CDL. Purity and the independent checks (E6) reduce, but don't remove, this problem.
2. **Calendar-year labels simplify cane,** a multi-year crop (H-20).
3. **Earth Engine sets very dark negative values to 0,** and it's noncommercial only.
4. **Only pixels inside fields were stored,** so image-patch models aren't possible.
5. **Corn barely exists in Iberia,** so the parish swap can't test corn.
6. **Several papers so far read at abstract level only:** Roberts, Karasiak and Olofsson are next to read in full.
7. **The crop calendar comes from industry pages;** to be confirmed from an LSU AgCenter guide.

---

## Part 11. Likely questions, with short answers

- **"Why not a random split?"** Neighbours and repeated years leak. Roberts 2017, Karasiak 2022 and Ploton 2020. Plus E4 measures the leak on our data.
- **"Why 10 km blocks?"** We measured: crop similarity stops falling at about 7.5 km. 10 km gives 43 blocks with rare crops spread out. E8 tests 5 km too.
- **"Your accuracy is 90 %. So what?"** "Always cane" gets 62 %. We report macro F1, per-crop F1 and intervals, and compare against floors.
- **"Are your labels right?"**
  - CDL sugarcane in Louisiana is about 93–97 % correct per pixel, from NASS's metadata and Di Tommaso 2024.
  - We measure purity per field.
  - We check against NASS acres and an independent map.
  - And we say openly that it's still CDL.
- **"Did cleaning inflate the results?"** No. We clean training data only, report tests on all fields, and E8 shows sensitivity to the cleaning settings.
- **"Why download 105 GB if models get 173 MB?"**
  - The small table is computed from the big one.
  - Every cleaning change rebuilds it.
  - The main deep model and Module B need pixels.
- **"Will it work in Pakistan?"** The parish swap (E3) is our first measure of transfer. Muqaddas 2024 shows a Punjab drop from 0.99 to 0.9 across districts. The area-of-applicability method comes next.
- **"Why LightGBM?"** A strong standard tabular model. We found no Sentinel-2 crop study of it specifically, so we say so.
- **"Is the confidence reliable?"** E5 checks it and recalibrates it, following Niculescu-Mizil & Caruana 2005.

---

## Part 12. Where things stand and what's next

**Done:**
- data grabbed and verified (Parts 1–2);
- literature checked;
- protocol written ([experiment_protocol.md](../design/experiment_protocol.md)) and literature notes ([literature_round3.md](../research/literature_round3.md));
- pipeline handbook ([pipeline_handbook.html](../learning/pipeline_handbook.html)).

**Order of work, once you approve:**
1. Label purity from Earth Engine CDL, then plots for you to choose the cut-off.
2. Crop-sequence counts and the odd photos.
3. Blocks and folds, saved.
4. The loader (cleaning plus features), then the image-similarity check on block size.
5. E1, then E4, E5, E2, E3, E7, E8.
6. E6, once the NASS and Di Tommaso data are confirmed.

**Your decisions still open:**
1. Multi-class (recommended) or binary.
2. 20 m edges, plus approving the cut-offs after the plots.
3. Pixel Random Forest: keep as optional, or drop.
4. Approve the protocol, including E4.
5. Optionally, a NASS Quick Stats API key, for yearly parish acreage.

I can save this explanation as a note in `docs/learning/` so you can reread it before the presentation.
