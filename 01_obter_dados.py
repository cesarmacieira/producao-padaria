"""ETAPA 1 - Baixa as bases públicas para data/brutos. A base da padaria francesa exige conta gratuita no Kaggle."""
import io
import tarfile
import urllib.request

from config import BRUTOS

DDOP = "https://codeload.github.com/d3group/ddop/tar.gz/refs/heads/master"
FRESH = "https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/resolve/main/data/train.parquet"


def main() -> None:
    for p in ("ddop", "francesa", "fresh"):
        (BRUTOS / p).mkdir(parents=True, exist_ok=True)
    if not (BRUTOS / "ddop" / "bakery_data.csv").exists():
        with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(DDOP).read())) as t:
            for m in t.getmembers():
                if "/datasets/data/" in m.name and m.name.endswith(".csv"):
                    (BRUTOS / "ddop" / m.name.split("/")[-1]).write_bytes(t.extractfile(m).read())
    if not (BRUTOS / "fresh" / "train.parquet").exists():
        urllib.request.urlretrieve(FRESH, BRUTOS / "fresh" / "train.parquet")
    if not (BRUTOS / "francesa" / "Bakery sales.csv").exists():
        import kaggle
        kaggle.api.dataset_download_files("matthieugimbert/french-bakery-daily-sales", str(BRUTOS / "francesa"), unzip=True)
    print("bases em", BRUTOS)


if __name__ == "__main__":
    main()
