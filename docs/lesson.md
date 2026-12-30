# Lesson: whole-slide heatmaps, or why where you look changes what you score

A tissue slide holds hundreds of thousands of cells. Nobody counts them all by eye. A reader, usually a pathologist (a doctor who diagnoses disease from tissue), picks a few small areas, counts there, and reports one number for the patient. This lesson asks how much of that number comes from the tumour and how much from the picking. It stands alone: you need no code and no pictures. The results come from real, public breast cancer biopsies unless a sentence says otherwise.

## 1. The problem

### A marker of growth

Cancer grows because cells keep dividing. Ki-67 is a protein found in the nucleus, the round centre that holds the DNA, of cells that are dividing or preparing to. Resting cells have almost none. So the share of tumour cells with Ki-67 hints at how fast a tumour is growing.

To see it, a thin slice of tissue is treated with an antibody, a protein that sticks only to Ki-67. A chemical step leaves a brown colour, from a dye called DAB, wherever the antibody stuck. A second dye, haematoxylin, turns the other nuclei blue. This method is immunohistochemistry, or IHC. The Ki-67 index is simple:

Ki-67 index = brown tumour nuclei / all tumour nuclei x 100

### Why the number matters

In a common type of early breast cancer, one that responds to hormones and does not carry extra HER2, a growth-signal protein, the index can help decide whether a patient needs chemotherapy. The International Ki67 in Breast Cancer Working Group, the expert group behind the main guidance, advised in 2021 that only the two ends of the scale are safe to act on: 5% or less, and 30% or more. In between, readers disagree too much. This lesson uses those two cut-offs to sort slides into three groups: low, middle and high.

### A slide is far bigger than a photo

A scanner turns a glass slide into a whole-slide image. The largest one used here is 66,205 pixels wide and 73,817 high, which is 4.9 billion pixels. A phone photo has around 12 million. No screen can show it and few programs can load it at once.

So the file is a pyramid. The bottom layer is the full, sharp picture. Each layer above it is a smaller copy. The layers are cut into tiles, small squares that can be read one by one. A map app works in the same way: zoomed out, you see a coarse picture, and as you zoom in it fetches sharp tiles only for the part on your screen.

### The hotspot debate

Ki-67 is rarely spread evenly. One corner of a tumour may be full of brown nuclei while another has hardly any. An area with the most brown is called a hotspot. There are two schools.

- **Hotspot scoring:** find the busiest area and count there. The thinking is that the fastest-growing part of a tumour may matter most.
- **Average scoring:** count in several areas and report the slide as a whole.

The working group prefers the average. In one of its studies, with 30 biopsies and 22 laboratories, agreement was 0.87 for the average and 0.84 for the hotspot, where 1 is perfect. That gap was too small to prove that one is more repeatable. Another study, by Robertson and colleagues, showed how much the choice moves the number. In the same tumours, hotspot programs gave a median of 21.6% to 35.7%, depending on how a hotspot was defined. The whole tumour gave 15.9%. The median is the middle value when all values are lined up. Their hotspot scores still said something about how patients did, though the whole-tumour score held up better once other risk factors were counted. So a hotspot is not a useless number. It is a different number.

## 2. The idea: score every place, then play the reader

If a computer counts every nucleus on the slide, we know the score at every possible place. Then we can act out any way of choosing areas, thousands of times, and watch how far the answer moves. A person can never do that experiment, because a person cannot forget the slide between tries.

### From slide to cells in five steps

1. **Find the tissue.** On a coarse copy of the slide, separate coloured tissue from empty glass. Most of a slide is glass, and skipping it saves hours.
2. **Read tiles.** Load the tissue at full sharpness, one tile at a time. Tiles overlap a little, so that a nucleus on an edge is seen whole and counted once.
3. **Outline each nucleus.** InstanSeg, a neural network that others trained and published, draws an outline around each nucleus it can find.
4. **Split the colour.** Each pixel is a mix of blue and brown dye. A method called colour deconvolution works out how much of each there is. A nucleus is brown when its brown part passes a fixed limit.
5. **Keep nuclei that look like tumour.** Tissue also holds immune cells and support cells. A small filter keeps nuclei that are large, fairly round and among similar ones.

Places that are brown all over, between the cells too, are left out. Section 5 tells why. What remains is a list: where each tumour-like nucleus sits, and whether it is brown.

### From cells to a heatmap

Draw a circle half a millimetre wide, about what a microscope shows at high power. This lesson calls it a field. Count the tumour-like nuclei inside, work out the index, then move the circle by a twentieth of a millimetre and do it again, over the whole slide. Colour each place by its number. That is the heatmap: pale where few nuclei are brown, strong pink where many are. A field counts only if at least half of it is tissue and it holds at least 100 tumour-like nuclei.

### The ways of choosing

- **Whole slide:** every tumour-like nucleus on the list. This is our reference.
- **The hottest field:** the single highest field, as a computer would find it.
- **A reader's hotspot:** a random field from the hottest 5%, because a person spots a hot area but not the exact hottest circle. This is an assumption, not a measurement of people.
- **Random fields:** 1, 3, 4, 5 or 10 fields dropped at random, with their cells added together.
- **One from each level:** one field from each quarter of the slide, coldest to hottest, averaged. It borrows one idea from the working group's method: look at every staining level. The real method judges the levels by eye and chooses the number of fields from their size.

## 3. A worked example

Take one biopsy, called bau-09a. A needle biopsy is a thin rod of tissue taken with a hollow needle. This one has about 9 square millimetres of tissue.

**The whole slide.** The computer kept 8,134 tumour-like nuclei, and 880 are brown. 880 / 8,134 = 10.8%. Middle group.

**The hottest field.** It holds 242 tumour-like nuclei, and 86 are brown. 86 / 242 = 35.5%. High group. Same slide, same counter, another answer about the patient.

**Four random fields.** This is the first draw the computer made for this example, not a chosen one.

- **Field 1:** 61 brown of 378, or 16.1%.
- **Field 2:** 123 brown of 514, or 23.9%.
- **Field 3:** 8 brown of 205, or 3.9%.
- **Field 4:** 21 brown of 274, or 7.7%.

Add them up: 213 brown of 1,371, or 15.5%. That is 4.7 points above the whole slide. A point here means one percentage point, so going from 10% to 15% is 5 points.

**How sure are we?** A 95% confidence interval is a range built so that, over many repeats, 95 out of 100 such ranges hold the true value. There are two ways to build one here. The computer does the arithmetic, but the idea fits in a sentence each.

- **Trust the cells.** Treat the 1,371 nuclei as 1,371 separate pieces of evidence. The range is 13.7% to 17.5%. It looks precise, and it misses the slide's 10.8%.
- **Trust the fields.** Treat the four fields as four pieces of evidence and look at how much they disagree: 3.9% to 23.9%. The range becomes 1.1% to 30.0%. It holds the 10.8%, and it honestly says that four fields settle very little here.

The rest of this lesson checks whether that story holds on more than one slide.

## 4. What we measured

### The slides

The slides come from a public set of breast needle biopsies from Bahçeşehir University in Turkey. It has 40 Ki-67 slides. One scan holds no tissue. We put the slides in a random order and scored the first 20. The plan was 24. It was cut to save computing time, not because of any result.

The computer found 896,347 nuclei on those 20 slides. Nine slides were then left out of the main results. Two had fewer than 2,000 tumour-like nuclei. On seven, less than 35% of the brown lay inside nuclei, where Ki-67 belongs. That is a sign that the stain or the scan could not be trusted for counting. This stain rule was not applied to a slide with almost no brown at all, which kept one slide in. Without that slide the main gap below is 23.1 points instead of 22.8, so it hardly matters.

That leaves **11 biopsies with 541,414 nuclei, of which 247,180 look like tumour**. By the whole-slide index, 4 fall in the low group, 7 in the middle and none in the high group.

Eleven is a small number. Read the results as a careful demonstration, not as a law.

### Hotspot against average

- **The gap is large.** The hottest field sat a median of 22.8 points above the whole slide. The smallest gap was 2.6 points and the largest 41.1.
- **It changes the group.** In 10 of 11 biopsies the hottest field put the patient in another group than the whole slide did.
- **A human-like hotspot is milder.** A random pick from the hottest 5% sat a median of 16.6 points above.

There is a calmer side to this. When we ranked the 11 biopsies from lowest to highest, the hottest field and the whole slide gave nearly the same order: a rank agreement of 0.95, where 1 is the same order. So the hotspot is not nonsense. It mostly runs on another scale. The harm comes from using a cut-off made for one scale on a number from the other. Do not lean on that 0.95 too hard, though. With the poorly stained slides put back, 18 in all, it fell to 0.80.

### Even a perfectly even slide has a hotspot

This is the idea most worth remembering. Suppose a tumour is perfectly even, with brown nuclei sprinkled at random. Small fields still wobble by chance. If you look at 2,000 fields and report the highest, you will always report something above the average.

To measure this we took each slide, kept every nucleus in place, and dealt the brown labels out at random like cards. Any true pattern was gone. The hottest field on these shuffled slides still sat a median of 9.2 points above the whole slide.

The real hottest field was higher than nearly all shuffled ones on 9 of 11 slides. On those nine, the brown is more clustered than chance allows. That can be biology, but uneven staining or uneven counting would look the same.

This does not mean that 9 of the 23 points are luck. The shuffle shows what an even slide would do. For the real hottest field we made another estimate: luck lifts it by about 4 points above the true level of its own spot.

Two details follow.

- **Small fields have hotter hotspots.** Going from a field 0.8 mm wide to one 0.3 mm wide raised the hottest score by a median of 8.4 points. Two laboratories with different field sizes would not get the same number.
- **Less tissue means a cooler hotspot.** Seeing only half of each biopsy lowered the hottest score by a median of 2.8 points. A maximum over fewer places can only fall. The average moved about as much, 2.5 points, but it can go either way, so it has no built-in lean.

### How many random fields are enough?

We dropped one random field 2,000 times on each slide, and each larger set 500 times. The typical error is the middle distance from the whole-slide score.

- **1 field:** typical error 5.4 points. It lands in another group 27% of the time.
- **3 fields:** 3.2 points, 16%.
- **4 fields:** 2.8 points, 14%.
- **5 fields:** 2.4 points, 12%.
- **10 fields:** 1.3 points, 7%.

The error is the median across slides, and the share is the mean across slides. More fields help, with less gained each time. Picking one field from each staining level gave an error of only 1.0 point with four fields. That is not a fair race: the levels were made from the very scores we want to estimate. Take it as the best case, not as what a reader would reach.

### The trap of the neighbours

An earlier study in this series, on the marker PD-L1, found that counting 100 cells in one place gives a range that is far too confident. Here is the same test on whole Ki-67 slides. Each line gives how often a 95% range, built by trusting every cell, held the whole-slide score. It should be 95%. The figures are averages over the 11 slides.

- **Cells picked all over the slide:** 95%, for any number of cells.
- **Cells from one spot:** 58% with 100 cells, 47% with 200, 36% with 500 and 31% with 1,000.
- **Cells split over five spots:** 79% with 100 cells and 50% with 1,000.

The slides differ a lot. For 500 cells in one spot, the best slide reached 87% and the worst 12%.

The odd part is the direction. Counting more cells in one spot made the range *less* truthful. More cells make the range narrower, but they are more cells from the same neighbourhood. The estimate gets very sure about that spot, and the spot is not the slide.

Neighbouring cells are alike, so they repeat each other. Statisticians call the cost the design effect: how many times larger the squared error is than with separate cells. For 500 cells in one spot it was a median of 20, and it ran from 3 to 43 between slides. Take the median and divide: 500 / 20 = 25. Those 500 cells told us about as much as 25 cells picked all over the slide.

The cure is to let the fields speak: build the range from how much they disagree. We tested it with the half-millimetre fields a reader would use, 1,000 times on each slide.

- **Four fields:** the range that trusts cells held the slide's score 44% of the time. The range that trusts fields held it 93% of the time.
- **Ten fields:** 46% against 97%.

The cure is not perfect. With four fields, one slide reached only 76%. This can happen when most of a slide is cold and a small part is hot: four fields may all miss the hot part, agree with each other, and look sure. And the honest range is wide, a median of 20 points for four fields and 11 for ten.

### Did our own choices make the result?

We ran everything again three ways.

- **Counting every nucleus, not only the tumour-like ones:** the hottest field sat 19.9 points above the slide and changed the group on 8 of 11.
- **Calling only strongly brown nuclei brown:** 20.6 points, 8 of 11.
- **Keeping the slides with much brown outside the nuclei, 18 in all:** 22.5 points, 15 of 18.

The exact numbers move. The large gap and the changed groups stay. What weakened was the shared order, as told above.

## 5. How far can the counter be trusted?

Every number above rests on the counter, so it was tested on pictures where people had labelled the nuclei.

**The colour call is good. Finding pale nuclei is not.** The test used 6 small breast tissue pictures with 881 labelled nuclei. The counter found 68% of them. Of its finds, 84% were real nuclei. For the nuclei it did find, it chose the right colour 99% of the time. But it found 92% of the brown nuclei and only 61% of the blue ones. Missing blue ones pushes the score up: by 19 points on average on these pictures, and by 47 on the worst. On 35 more pictures with 5,291 labelled nuclei the story was the same: 90% of brown and 59% of blue found, and a score 15 points too high.

That is a big error. Those pictures look paler to us than our slides, and changing one brightness setting cut the error to 9 points. On the 11 slides used here, the same change moved the index from 11.2% to 8.8%, in a sample of 33 small windows. So the setting matters less on our slides. How large the error is there, nobody has measured. The working group warns about the same thing in human reading: if the blue nuclei are too pale, the index comes out too high.

**The tumour filter is decent.** It learned the shape of tumour nuclei from NuCLS, a public set of labelled breast cancer nuclei. On 22 slides it had not seen, it kept 90% of tumour nuclei and 17% of immune cells. It also kept 51% of support cells, which is a weak spot. It cannot tell cancer from normal gland cells.

**Haze can fake a hotspot.** On one slide a patch was brown all over, between the cells too. The first version of the counter reported a hotspot of 95% there. Pale nuclei had vanished in the haze and only dark ones were left to count. A person would skip that patch at once. The program now measures the brown between cells, and leaves such places out on every slide. This rule was added after we had seen that result. The hottest field on that slide is now 61%. The lesson is general: a program that searches for a maximum will find your worst artefact, because artefacts are extreme. Look at every hotspot before you believe it.

## 6. How the code does it

- **Reading.** The program asks the slide file for one region at one sharpness, so a file of billions of pixels never sits in memory.
- **Outlining and measuring.** Each tile goes through the network. For each nucleus the program stores position, size, shape, blue, brown and the haze around it. After that the picture is no longer needed. A slide has become a table.
- **Scoring all fields fast.** The positions go into a search tree, a structure that answers "which cells lie within 250 micrometres, a quarter of a millimetre, of this point?" without checking every cell. Scoring thousands of circles takes seconds.
- **Acting out the reader.** A loop picks fields, adds up the cells and stores the result, hundreds to thousands of times for each way of choosing. The spread of those results is the answer. The random numbers start from a fixed seed, so the run can be repeated exactly.
- **The web page.** It loads small picture tiles as you zoom, like a map, plus a list of cells. When you drop a field it counts the cells inside, right in the browser. No picture is sent anywhere. A test checks that the page and the Python code give the same numbers.

On the page you can drop your own fields and see your score next to the slide's, the hottest field, and both kinds of range. "Try it blind" hides the heatmap and the answers until you have chosen, which is the fairest way to feel the problem.

## 7. Limits

- **There is no true score.** The slides came with no pathologist score and no tumour outline. "Whole slide" means this counter over all the tissue. We measured how far the choice of area moves the score, not whether the score is right.
- **Eleven biopsies from one hospital.** None fell in the high group. Large surgical pieces may behave differently. Another study found that biopsies score higher than surgical pieces from the same patients, by a median of 5.3 points.
- **The counter may err unevenly.** If it misses more pale nuclei in one area than another, it creates patches that are not there. That was not measured.
- **By eye, some hottest fields look doubtful.** Many sit at the edge of the tissue with few cells. No pathologist has checked them.
- **No patients were followed.** Nothing here shows which way of scoring predicts outcome better.
- **The reader is simulated.** Real people do not pick fields at random, and nobody was tested.

This is a research and teaching demo. It is not a medical device and not for diagnosis.

## 8. Check yourself

1. **A colleague says: "We always find a hotspot, so every tumour must be uneven." What is wrong?**
   Even a perfectly even slide has a hottest field, because small samples wobble and you report the highest. On our shuffled slides it still sat 9.2 points above the average. Compare the real hotspot with shuffled ones before you call the tumour uneven.
2. **You count 1,000 cells in one spot and get a narrow range. Why should you worry?**
   Neighbours are alike, so the cells repeat each other. In our slides such a range held the whole-slide score only 31% of the time. The range describes the spot, not the slide.
3. **You can count 500 cells. One field of 500 or five fields of 100?**
   Five fields of 100, spread out. They sample five neighbourhoods. Then build the range from how much the five fields disagree, not from the 500 cells. Expect it to be wide.
4. **The hottest field and the whole slide rank the patients in nearly the same order. Can they share a cut-off?**
   No. The order is alike but the scale is not. On slides above 5%, the hottest field was two to three times higher, so a 30% cut-off made for averages would call many more patients high.
5. **A program reports a hotspot of 95%. What do you do first?**
   Look at it. Searching for a maximum also finds folds, haze and dirt. Check that the brown is inside the nuclei, that pale nuclei are being counted, and that the field holds enough cells.

## Words to know

- **Whole-slide image:** a scan of an entire glass slide, often billions of pixels.
- **Pyramid:** the same picture stored at several sharpness levels.
- **Tile:** a small square of the picture that can be read alone.
- **Ki-67 index:** the share of tumour nuclei that are brown.
- **Field:** the small area a reader looks at, here a circle.
- **Hotspot:** the area with the highest share of brown nuclei.
- **Heatmap:** a picture that colours each place by its score.
- **Colour deconvolution:** splitting a colour into the dyes that made it.
- **Point:** one percentage point.
- **95% confidence interval:** a range that should hold the true value 95 times out of 100.
- **Design effect:** how many times the squared error grows because neighbours are alike.
- **Artefact:** something in the picture that comes from the preparation or the scan, not from the tissue.

The sources, each with one line on what it supports, are in [sources.md](sources.md).
