"""Title-pattern classifiers for AI method and data modality (first matching class is primary)."""
import re

METHOD_PATTERNS = {
    "Deep learning (CNN)": [r"convolutional neural", r"\bcnn\b", r"u-net", r"unet",
                            r"resnet", r"vgg", r"densenet", r"efficientnet", r"yolo"],
    "Deep learning (other)": [r"deep learning", r"deep neural", r"autoencoder",
                              r"generative adversarial", r"\bgan\b", r"\blstm\b",
                              r"recurrent neural", r"\brnn\b", r"attention mechanism"],
    "Transformer / LLM": [r"transformer", r"\bbert\b", r"gpt", r"large language model",
                          r"\bllm\b", r"foundation model", r"vision transformer"],
    "Traditional ML": [r"random forest", r"support vector", r"\bsvm\b", r"gradient boosting",
                       r"\bxgboost\b", r"decision tree", r"logistic regression",
                       r"naive bayes", r"\bknn\b", r"ensemble"],
    "NLP": [r"natural language processing", r"\bnlp\b", r"text mining",
            r"text classification", r"sentiment analysis", r"named entity"],
    "Reinforcement learning": [r"reinforcement learning"],
}

MODALITY_PATTERNS = {
    "Medical imaging": [r"imaging", r"radiograph", r"x-ray", r"mri", r"ultrasound",
                        r"mammogra", r"fundus", r"dermoscop", r"histopath", r"endoscop",
                        r"ct scan", r"ct image", r"medical image", r"radiology"],
    "Genomics / omics": [r"genom", r"transcriptom", r"proteom", r"gene expression",
                         r"single-cell", r"rna-seq", r"biomarker", r"multi-omic"],
    "Clinical text / NLP": [r"clinical note", r"electronic health record", r"\behr\b",
                            r"clinical text", r"medical record", r"discharge summar"],
    "Tabular / EHR structured": [r"tabular", r"clinical data", r"patient data",
                                 r"registry", r"retrospective", r"predict.*mortality",
                                 r"risk predict", r"prognos"],
    "Signals / waveforms": [r"electrocardiogra", r"\becg\b", r"\beeg\b", r"wearable",
                            r"signal processing", r"time series"],
    "Drug discovery": [r"drug discover", r"drug design", r"drug repurpos",
                       r"molecular docking", r"virtual screening"],
}


def classify_method(title):
    if not isinstance(title, str):
        return []
    title_lower = title.lower()
    methods = []
    for method, patterns in METHOD_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, title_lower):
                methods.append(method)
                break
    return methods


def classify_modality(title):
    if not isinstance(title, str):
        return []
    title_lower = title.lower()
    modalities = []
    for modality, patterns in MODALITY_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, title_lower):
                modalities.append(modality)
                break
    return modalities
