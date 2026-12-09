import pandas as pd, sys
causes=pd.read_csv(sys.argv[1])['cause_name'].tolist()
U="https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics/uspstf-a-and-b-recommendations"
K=lambda s:f"https://view-health-screening-recommendations.service.gov.uk/{s}/"
W={"cerv":"https://www.who.int/publications/i/item/9789240030824","tb":"https://www.who.int/publications/i/item/9789240022676","syph":"https://www.who.int/publications/i/item/9789241550093"}
pos={
"Breast cancer":(["USPSTF B: breast cancer screening (current release Apr 2024; prior rec A/B)","UK NSC: breast cancer recommended (NHS Breast Screening Programme)"],[U,K("breast-cancer")],""),
"Cervical cancer":(["USPSTF A: cervical cancer screening (Aug 2018)","UK NSC: cervical cancer recommended","WHO 2021 guideline for screening and treatment of cervical pre-cancer lesions"],[U,K("cervical-cancer"),W["cerv"]],""),
"Colon and rectum cancer":(["USPSTF A/B: colorectal cancer screening (May 2021; prior A/B)","UK NSC: bowel cancer recommended (review Aug 2018)"],[U,K("bowel-cancer")],""),
"Tracheal, bronchus, and lung cancer":(["USPSTF B: lung cancer LDCT screening (Mar 2021; prior A/B)","UK NSC: targeted lung cancer screening recommended (June 2022)"],[U,K("lung-cancer")],"targeted (high-risk smokers) rather than whole-population screening; counted because both bodies issue a screening recommendation for asymptomatic people"),
"Aortic aneurysm":(["USPSTF B: AAA one-time ultrasound, men 65-75 who ever smoked (Dec 2019; prior A/B)","UK NSC: AAA recommended, men aged 65 (review Aug 2017)"],[U,K("abdominal-aortic-aneurysm")],""),
"Blindness and vision loss":(["UK NSC: diabetic retinopathy recommended (NHS Diabetic Eye Screening; review Dec 2016)","UK NSC: vision defects (child, 4-5 y) recommended (Aug 2019)","UK NSC: congenital cataracts (newborn physical exam) recommended","USPSTF B: vision screening children 3-5 y for amblyopia (Sep 2017)"],[K("diabetic-retinopathy"),K("vision-defects"),K("congenital-cataracts"),U],"diabetic eye screening counted per protocol"),
"Age-related and other hearing loss":(["UK NSC: hearing (newborn) recommended - permanent hearing loss (NHS Newborn Hearing Screening; review Nov 2020)"],[K("hearing-newborn")],"borderline: congenital/permanent childhood hearing loss sits within this GBD cause; adult hearing loss screening is NOT recommended by UK NSC; USPSTF newborn hearing topic is inactive"),
"HIV/AIDS":(["USPSTF A: HIV screening ages 15-65 and in pregnancy (Jun 2019)","UK NSC: HIV in pregnancy recommended (Apr 2018)"],[U,K("human-immunodeficiency-virus")],""),
"Sexually transmitted infections excluding HIV":(["USPSTF A: syphilis screening (non-pregnant at increased risk Sep 2022; pregnancy, prior A)","USPSTF B: chlamydia and gonorrhea screening in sexually active women (Sep 2021; prior A/B)","UK NSC: syphilis in pregnancy recommended (Jul 2020)","WHO 2017 guideline on syphilis screening and treatment for pregnant women"],[U,K("syphilis"),W["syph"]],""),
"Tuberculosis":(["USPSTF B: latent TB infection screening in adults at increased risk (May 2023; prior A/B)","WHO 2021 consolidated guidelines on TB, module 2: systematic screening for TB disease"],[U,W["tb"]],"risk-group (not whole-population) screening"),
"Diabetes mellitus":(["USPSTF B: prediabetes and type 2 diabetes screening, adults 35-70 with overweight/obesity (Aug 2021; prior A/B)"],[U],"UK NSC does NOT recommend population diabetes screening"),
"Depressive disorders":(["USPSTF B: depression screening in adults (Jun 2023; prior A/B) and MDD in adolescents 12-18 (Oct 2022; prior A/B)"],[U],"UK NSC does NOT recommend depression screening"),
"Anxiety disorders":(["USPSTF B: anxiety screening children/adolescents 8-18 (Oct 2022) and adults <=64 (Jun 2023)"],[U],"first issued late in the 2015-2023 window (2022/2023)"),
"Alcohol use disorders":(["USPSTF B: screening for unhealthy alcohol use in adults (Nov 2018; prior A/B)"],[U],"borderline: target is 'unhealthy alcohol use', broader than alcohol use disorder; UK NSC does NOT recommend alcohol misuse screening"),
"Drug use disorders":(["USPSTF B: screening for unhealthy drug use in adults by asking questions (Jun 2020)"],[U],"borderline: target is 'unhealthy drug use'"),
"Hemoglobinopathies and hemolytic anemias":(["UK NSC: sickle cell and thalassaemia (antenatal) recommended","UK NSC: sickle cell disease (newborn) recommended (Mar 2017)"],[K("sickle-cell-and-thalassaemia"),K("sickle-cell-disease-newborn")],"newborn/antenatal target is itself within this cause, per protocol"),
"Congenital birth defects":(["UK NSC: fetal anomalies (18-20 week scan, Jan 2016), Down's/Edwards'/Patau's syndromes (antenatal), neural tube defect, congenital heart disease (newborn exam) recommended"],[K("fetal-anomalies"),K("downs-syndrome"),K("neural-tube-defect"),K("congenital-heart-disease")],"antenatal/newborn programmes whose targets (chromosomal anomalies, NTD, CHD) are GBD sub-causes of congenital birth defects"),
"Endocrine, metabolic, blood, and immune disorders":(["UK NSC newborn blood spot: congenital hypothyroidism (Mar 2017), PKU (Mar 2017), MCADD (Nov 2015), MSUD, IVA, GA1, HCU, tyrosinaemia type 1 recommended"],[K("congenital-hypothyroidism"),K("pku"),K("mcadd")],"BORDERLINE: inborn errors of metabolism / congenital hypothyroidism are sub-conditions of this GBD residual cause; drop in sensitivity analysis. Cystic fibrosis (newborn, recommended) not used because its GBD placement was not verified"),
"Maternal disorders":(["USPSTF B: hypertensive disorders of pregnancy screening (Sep 2023; prior preeclampsia rec A/B)","USPSTF B: gestational diabetes screening (Aug 2021; prior A/B)"],[U],"BORDERLINE: antenatal screening of pregnant persons; UK NSC does NOT recommend pre-eclampsia or gestational diabetes screening"),
"Neonatal disorders":(["USPSTF A/B: Rh(D) incompatibility blood typing/antibody testing in pregnancy (Feb 2004, in force 2015-2023)"],[U],"BORDERLINE: target is haemolytic disease of the fetus/newborn (GBD neonatal sub-cause); UK NSC lists blood group/RhD status as NOT recommended"),
"Interpersonal violence":(["USPSTF B: intimate partner violence screening in women of reproductive age (current Jun 2025; prior A/B, in force 2015-2023)"],[U],"BORDERLINE: screening for exposure to violence rather than a disease"),
"Urinary diseases and male infertility":(["USPSTF B: asymptomatic bacteriuria screening in pregnant persons (Sep 2019; prior A/B)"],[U],"BORDERLINE: pregnancy-only; UK NSC does NOT recommend asymptomatic bacteriuria screening"),
}
neg_notes={
"Prostate cancer":"USPSTF prostate screening is not grade A/B (not on A&B list); UK NSC targeted programme for BRCA2 carriers recommended only in March 2026 (outside 2015-2023 window, targeted). Coded 0",
"Hypertensive heart disease":"USPSTF A hypertension screening exists, but hypertension is a GBD risk factor, not this cause. Coded 0 (borderline; candidate for sensitivity analysis)",
"Cirrhosis and other chronic liver diseases":"USPSTF B/A hepatitis B and C infection screening and UK NSC antenatal hepatitis B target infection, not a GBD cause outcome. Coded 0 (borderline)",
"Liver cancer":"HBV/HCV infection screening exists (USPSTF, UK NSC antenatal HBV) but targets infection, not liver cancer. Coded 0",
"Acute hepatitis":"HBV/HCV screening targets chronic infection, not acute hepatitis. Coded 0 (borderline)",
"Self-harm":"USPSTF suicide-risk screening is not grade A/B (topic listed only for depression). Coded 0",
"Oral disorders":"USPSTF dental caries B recommendations are fluoride interventions, not screening. Coded 0",
"Falls":"USPSTF B falls recommendation is an exercise intervention, not screening. Coded 0",
"Atrial fibrillation and flutter":"UK NSC: atrial fibrillation screening NOT recommended; no USPSTF A/B. Coded 0",
"Alzheimer's disease and other dementias":"UK NSC: dementia screening NOT recommended. Coded 0",
"Chronic kidney disease":"UK NSC: kidney disease screening NOT recommended. Coded 0",
"Ovarian cancer":"UK NSC: ovarian cancer NOT recommended. Coded 0",
"Stomach cancer":"UK NSC: stomach cancer NOT recommended. Coded 0",
"Bladder cancer":"UK NSC: bladder cancer NOT recommended. Coded 0",
"Lip and oral cavity cancer":"UK NSC: oral cancer NOT recommended. Coded 0",
"Protein-energy malnutrition":"UK NSC 'growth' (child height/weight at school entry) targets growth disorders, not protein-energy malnutrition. Coded 0",
"Ischemic heart disease":"USPSTF B statin recommendation is preventive medication, not screening; UK NSC vascular risk NOT recommended. Coded 0",
}
rows=[]
for c in causes:
    if c in pos:
        s,u,n=pos[c]; rows.append(dict(cause_name=c,has_screening=1,sources=" | ".join(s),urls=" | ".join(u),note=n))
    else:
        rows.append(dict(cause_name=c,has_screening=0,sources="",urls="",note=neg_notes.get(c,"no USPSTF A/B screening recommendation, WHO population-screening guidance, or UK NSC recommended programme identified for this cause in the retrieved sources")))
assert set(pos)<=set(causes), set(pos)-set(causes)
assert set(neg_notes)<=set(causes), set(neg_notes)-set(causes)
pd.DataFrame(rows).to_csv(sys.argv[2],index=False)
print(sum(r['has_screening'] for r in rows))
