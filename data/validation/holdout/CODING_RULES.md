# Reference coding rules (title-level)

For each title, assign the GBD Level 3 cause(s) the study is about, using only exact names from
`cause_list.csv` (115 causes). Work from the title alone.

1. Code the condition the study is about: the disease of the patients, images or records analysed.
   Do not code conditions mentioned only as context, a stratifier, a setting or a comparison group.
2. Only the 115 listed causes. A condition outside the list gets NONE, even if GBD models it
   elsewhere (for example non-melanoma skin cancer, neuroblastoma, meningioma).
3. A generic group with no identifiable Level 3 cause gets NONE: "cardiovascular disease", "heart
   disease", "cardiac disease", "arrhythmia", "cancer", "tumour", "lung disease", "skin lesions",
   "chest X-ray abnormalities", "musculoskeletal disorders". Residual categories (for example
   "Other cardiovascular and circulatory diseases") are only for specific conditions GBD places
   there, not for a generic group.
4. Conditions that are not GBD causes get NONE: sepsis, sleep apnoea, heart failure (an impairment,
   unless the underlying cause is named), pressure injury, mpox, generic surgical complications.
5. Code a sequela or complication to the cause GBD attributes it to: diabetic retinopathy and
   diabetic macular oedema -> Diabetes mellitus; diabetic foot -> Diabetes mellitus; diabetic
   kidney disease -> Chronic kidney disease; keratoconus, glaucoma, cataract, AMD and other specific
   eye conditions -> Blindness and vision loss.
6. Skin cancer with type not stated -> NONE; melanoma only if named.
7. A title naming several conditions as objects of study gets all of them.
8. Purely anatomical or physiological work with no disease (organ segmentation, bone age, heart
   rate estimation) gets NONE.
9. Non-medical titles (sport, agriculture, traffic, retail, education) get NONE and the flag nonmed.

Output: one line per title, `hid|CAUSES|NOTE`, where CAUSES is NONE or exact cause names separated
by `;`, and NOTE is empty or any of: `ambig: <reason>` (genuinely uncertain), `nonmed`, `not AI`
(AI/ML clearly not a central method), separated by `; `.
