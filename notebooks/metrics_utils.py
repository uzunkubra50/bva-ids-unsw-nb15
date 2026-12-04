"""Ortak metrik hesaplama, hata analizi ve performans/bellek olcum yardimcilari.

Hazirlayan: Ali Huseyinoglu (233311068) — ali-model dali
Proje 6: Siber Guvenlik Loglarinda Saldiri Tespiti (UNSW-NB15)

Kullanim (notebooks/03_model.ipynb ve diger defterler):
    import metrics_utils as mu
"""
from __future__ import annotations

import os
import platform
import time
import tracemalloc
from contextlib import contextmanager
from typing import Any, Iterable

import numpy as np
import pandas as pd
import psutil
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

# Tekrarlanabilirlik sabiti (tum ekip icin ortak)
SEED = 42

# Modele X (ozellik) olarak KESINLIKLE verilmeyecek sutunlar:
# - Hedefler: label, attack_cat (target leakage!)
# - Meta / sentetik bayrak: is_synthetic, kaynak_dosya
# - Ham kimlik ve mutlak zaman: srcip, dstip, stime, ltime, stime_ts, ltime_ts, dakika
#   (Laboratuvar IP'lerini ve tarih araligini ezberlemeyi onlemek icin cikarilir.)
NON_FEATURE_COLS = {
    "label",
    "attack_cat",
    "is_synthetic",
    "kaynak_dosya",
    "srcip",
    "dstip",
    "stime",
    "ltime",
    "stime_ts",
    "ltime_ts",
    "dakika",
}

CATEGORICAL_COLS = ["proto", "state", "service", "port_sinifi"]

# Kubra'nin 01_veri_hazirlama.ipynb icinde urettigi davranissal / guvenlik ozellikleri
KUBRA_ENGINEERED_COLS = [
    "saat",
    "byte_orani",
    "paket_basi_byte",
    "port_sinifi",
    "iyi_bilinen_port",
    "src_farkli_port_1dk",
    "src_farkli_hedef_1dk",
    "src_baglanti_1dk",
]


def ozellik_sutunlarini_ayir(columns: Iterable[str]) -> tuple[list[str], list[str]]:
    """Verilen sutun listesinden (kategorik, sayisal) ozellik listelerini dondurur."""
    cols = list(columns)
    cat_cols = [c for c in CATEGORICAL_COLS if c in cols]
    num_cols = [c for c in cols if c not in NON_FEATURE_COLS and c not in cat_cols]
    return cat_cols, num_cols


def donanim_bilgisi() -> dict[str, Any]:
    """Tekrarlanabilir raporlama icin makine ve kutuphane surum bilgisini dondurur."""
    import pyspark
    import sklearn

    ram_gb = round(psutil.virtual_memory().total / (1024**3), 1)
    return {
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "cpu_mantiksal_cekirdek": os.cpu_count(),
        "toplam_ram_gb": ram_gb,
        "python": platform.python_version(),
        "pyspark": pyspark.__version__,
        "scikit_learn": sklearn.__version__,
        "pandas": pd.__version__,
        "seed": SEED,
    }


def siniflandirma_metrikleri(
    y_true: np.ndarray | pd.Series,
    y_pred: np.ndarray | pd.Series,
    y_prob: np.ndarray | pd.Series | None = None,
) -> dict[str, Any]:
    """Sinif dengesizligine uygun ikili siniflandirma metriklerini hesaplar."""
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.asarray(y_pred, dtype=int)

    tn, fp, fn, tp = confusion_matrix(y_t, y_p, labels=[0, 1]).ravel()

    res: dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_t, y_p)), 5),
        "precision": round(float(precision_score(y_t, y_p, zero_division=0)), 5),
        "recall": round(float(recall_score(y_t, y_p, zero_division=0)), 5),
        "f1": round(float(f1_score(y_t, y_p, zero_division=0)), 5),
        "roc_auc": np.nan,
        "pr_auc": np.nan,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "fpr": round(float(fp / max(fp + tn, 1)), 5),
        "fnr": round(float(fn / max(fn + tp, 1)), 5),
    }

    if y_prob is not None and len(np.unique(y_t)) == 2:
        y_pr = np.asarray(y_prob, dtype=float)
        res["roc_auc"] = round(float(roc_auc_score(y_t, y_pr)), 5)
        res["pr_auc"] = round(float(average_precision_score(y_t, y_pr)), 5)

    return res


def spark_metrikleri(
    pred_df,
    label_col: str = "label",
    pred_col: str = "prediction",
    raw_col: str = "rawPrediction",
) -> dict[str, Any]:
    """Spark DataFrame uzerinde dagitik Confusion Matrix, P/R/F1 ve ROC/PR-AUC hesaplar."""
    from pyspark.ml.evaluation import BinaryClassificationEvaluator
    from pyspark.sql import functions as F

    agg = pred_df.agg(
        F.sum(F.when((F.col(label_col) == 0) & (F.col(pred_col) == 0), 1).otherwise(0)).alias("tn"),
        F.sum(F.when((F.col(label_col) == 0) & (F.col(pred_col) == 1), 1).otherwise(0)).alias("fp"),
        F.sum(F.when((F.col(label_col) == 1) & (F.col(pred_col) == 0), 1).otherwise(0)).alias("fn"),
        F.sum(F.when((F.col(label_col) == 1) & (F.col(pred_col) == 1), 1).otherwise(0)).alias("tp"),
    ).first()

    tn, fp, fn, tp = int(agg["tn"] or 0), int(agg["fp"] or 0), int(agg["fn"] or 0), int(agg["tp"] or 0)
    total = max(tn + fp + fn + tp, 1)
    acc = (tp + tn) / total
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)

    roc_auc = np.nan
    pr_auc = np.nan
    if raw_col in pred_df.columns:
        roc_eval = BinaryClassificationEvaluator(
            labelCol=label_col, rawPredictionCol=raw_col, metricName="areaUnderROC"
        )
        pr_eval = BinaryClassificationEvaluator(
            labelCol=label_col, rawPredictionCol=raw_col, metricName="areaUnderPR"
        )
        roc_auc = round(float(roc_eval.evaluate(pred_df)), 5)
        pr_auc = round(float(pr_eval.evaluate(pred_df)), 5)

    return {
        "accuracy": round(acc, 5),
        "precision": round(prec, 5),
        "recall": round(rec, 5),
        "f1": round(f1, 5),
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "fpr": round(fp / max(fp + tn, 1), 5),
        "fnr": round(fn / max(fn + tp, 1), 5),
    }


def esik_analizi(
    y_true: np.ndarray | pd.Series,
    y_prob: np.ndarray | pd.Series,
    esikler: Iterable[float] | None = None,
) -> pd.DataFrame:
    """Farkli karar esikleri icin Precision/Recall/F1 ve FP/FN (alarm yorgunlugu) tablosu uretir."""
    if esikler is None:
        esikler = np.round(np.arange(0.10, 0.91, 0.05), 2)

    y_t = np.asarray(y_true, dtype=int)
    y_pr = np.asarray(y_prob, dtype=float)
    n = max(len(y_t), 1)

    satirlar = []
    for t in esikler:
        y_p = (y_pr >= t).astype(int)
        m = siniflandirma_metrikleri(y_t, y_p)
        satirlar.append(
            {
                "esik": float(t),
                "precision": m["precision"],
                "recall": m["recall"],
                "f1": m["f1"],
                "tp": m["tp"],
                "fp": m["fp"],
                "fn": m["fn"],
                "tn": m["tn"],
                "alarm_orani_%": round(100.0 * (m["tp"] + m["fp"]) / n, 3),
                "kacirilan_saldiri_%": round(100.0 * m["fnr"], 3),
            }
        )
    return pd.DataFrame(satirlar)


def saldiri_turu_hata_analizi(
    y_true: np.ndarray | pd.Series,
    y_pred: np.ndarray | pd.Series,
    attack_cat: np.ndarray | pd.Series,
) -> pd.DataFrame:
    """attack_cat kiriliminda yakalanan (TP/TN) ve hatali (FN/FP) kayitlari raporlar."""
    df = pd.DataFrame(
        {
            "attack_cat": np.asarray(attack_cat, dtype=str),
            "y_true": np.asarray(y_true, dtype=int),
            "y_pred": np.asarray(y_pred, dtype=int),
        }
    )

    satirlar = []
    for kat, g in df.groupby("attack_cat"):
        toplam = len(g)
        dogru = int((g["y_true"] == g["y_pred"]).sum())
        hatali = toplam - dogru
        if kat == "Normal":
            tur = "Normal (FP analizi)"
            yakalama_pct = round(100.0 * dogru / max(toplam, 1), 2)
        else:
            tur = "Saldiri (FN analizi)"
            yakalama_pct = round(100.0 * dogru / max(toplam, 1), 2)
        satirlar.append(
            {
                "attack_cat": kat,
                "grup": tur,
                "toplam": toplam,
                "dogru": dogru,
                "hatali": hatali,
                "basari_orani_%": yakalama_pct,
                "hata_orani_%": round(100.0 * hatali / max(toplam, 1), 2),
            }
        )

    out = pd.DataFrame(satirlar).sort_values(
        by=["grup", "hata_orani_%"], ascending=[False, False]
    )
    return out.reset_index(drop=True)


def spark_saldiri_turu_hata_analizi(
    pred_df, label_col: str = "label", pred_col: str = "prediction", cat_col: str = "attack_cat"
) -> pd.DataFrame:
    """Spark DataFrame uzerinde attack_cat bazli hata analizi."""
    from pyspark.sql import functions as F

    ozet = (
        pred_df.groupBy(cat_col)
        .agg(
            F.count("*").alias("toplam"),
            F.sum(F.when(F.col(label_col) == F.col(pred_col), 1).otherwise(0)).alias("dogru"),
        )
        .toPandas()
    )
    ozet["hatali"] = ozet["toplam"] - ozet["dogru"]
    ozet["basari_orani_%"] = (100.0 * ozet["dogru"] / ozet["toplam"].clip(lower=1)).round(2)
    ozet["hata_orani_%"] = (100.0 * ozet["hatali"] / ozet["toplam"].clip(lower=1)).round(2)
    ozet["grup"] = np.where(
        ozet[cat_col] == "Normal", "Normal (FP analizi)", "Saldiri (FN analizi)"
    )
    return (
        ozet[
            [cat_col, "grup", "toplam", "dogru", "hatali", "basari_orani_%", "hata_orani_%"]
        ]
        .sort_values(by=["grup", "hata_orani_%"], ascending=[False, False])
        .reset_index(drop=True)
    )


def jvm_heap_mb(spark=None) -> float | None:
    """Aktif SparkSession varsa driver JVM heap kullanimini MB olarak dondurur."""
    if spark is None:
        return None
    try:
        rt = spark.sparkContext._jvm.java.lang.Runtime.getRuntime()
        return round((rt.totalMemory() - rt.freeMemory()) / (1024**2), 1)
    except Exception:
        return None


def python_rss_mb() -> float:
    """Mevcut Python surecinin RSS bellek kullanimini MB olarak dondurur."""
    return round(psutil.Process(os.getpid()).memory_info().rss / (1024**2), 1)


@contextmanager
def olcum_blogu(spark=None):
    """Bir kod blogunun duvar saati suresini, Python RSS ve JVM heap belleğini olcer.

    Kullanim:
        with olcum_blogu(spark) as m:
            model.fit(...)
        print(m["sure_sn"], m["rss_sonra_mb"], m["jvm_heap_mb"])
    """
    sonuc: dict[str, Any] = {}
    rss_once = python_rss_mb()
    jvm_once = jvm_heap_mb(spark)
    tracemalloc.start()
    t0 = time.perf_counter()
    try:
        yield sonuc
    finally:
        sure = time.perf_counter() - t0
        _, py_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rss_sonra = python_rss_mb()
        jvm_sonra = jvm_heap_mb(spark)
        sonuc.update(
            {
                "sure_sn": round(sure, 3),
                "rss_once_mb": rss_once,
                "rss_sonra_mb": rss_sonra,
                "rss_artis_mb": round(max(rss_sonra - rss_once, 0.0), 1),
                "py_heap_tepe_mb": round(py_peak / (1024**2), 1),
                "jvm_once_mb": jvm_once,
                "jvm_heap_mb": jvm_sonra,
            }
        )
