# Statement of Limitations

1. **Simulated data.** All records, canopy patches and outcomes are simulated. This is not a validated crop diagnosis and not treatment advice.
2. **Many stress events are missed.** On unseen plots the 15% queue finds 27.1% of stress events and misses 72.9%. Not selected does not mean safe.
3. **Healthy-looking plots are a blind spot.** In the Healthy group the queue missed all 4,386 stress events on unseen plots.
4. **Small gain over a simple rule.** Precision is 41.3%, compared with 38.6% for visiting the driest soil first.
5. **Both main sensors offline.** If soil moisture and canopy index are both missing, the ranking is close to random. The app then shows no risk.
6. **Wrong but normal-looking readings** cannot be detected. Sensors need regular checks.
7. **Savings are not proven.** They assume every visit to a stressed plot avoids the full 60 units. The data has no record of visits or treatments.
8. **Association is not cause.** Dry soil and weak canopy are linked with stress. This does not prove that any action prevents it.
9. **Same period only.** The test uses new plots from the same period, not a new season.
10. **Two yield-loss ranges.** The notebook and the files `field_review_queue.csv` and `decision_view_all.csv.gz` add one fixed margin to every record. Inside the queue, that range contains the real loss only about 51% of the time. The app and `index.html` use a corrected range that contains it about 94% of the time.
11. **Missing input file.** `Business_Context.json` was not supplied. Limits and costs come from the use case PDF.

**Release decision:** supervised pilot only. A person reviews every selected record.
