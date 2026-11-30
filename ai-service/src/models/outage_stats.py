"""
GridGuard AI - Equipment Failure Distribution Engine & Reliability Statistics
Student 3: AI Engineer 1 (Tabular ML & Grid Diagnostics)
Lane 2: AI Service (Tabular ML)

================================================================================
ENGINEERING CONTEXT & SCIENTIFIC DISTINCTION:
In power systems reliability engineering (IEEE Std 493 / IEEE Std 1366 / NERC GADS):
1. Incident Distribution vs. Actual Failure Rate:
   - Incident Count (N) & Percentage (%): The proportion of observed failure/outage
     events occurring on a specific asset class, manufacturer, or caused by a specific
     initiating mechanism. This reflects the *composition of recorded outages*.
   - Equipment Failure Rate (λ): The number of failures per unit of operating exposure
     (e.g., failures per 1,000 asset-years, or failures per million component-hours):
         λ = (Total Failures) / (Total Operating Exposure or Total Installed Population)
   
   CRITICAL METHODOLOGICAL DISTINCTION:
   If a dataset contains only failure records (without a denominator representing
   the total installed census of operating, non-failed assets or operational hours),
   event percentages CANNOT be represented as equipment failure rates. For instance,
   if 20% of outages occurred on Cables, this does NOT mean Cables have a 20% failure
   rate; it merely signifies that Cables account for 20% of recorded incidents.
   Inventing population numbers is scientifically invalid.

2. Severity Classification:
   - In the benchmark dataset, failure severity is captured via `Failure_Risk`
     categorized into 'High', 'Medium', and 'Low'.

This engine provides deterministic, precomputed, and safe multi-dimensional
distributions across Asset Type, Manufacturer, Severity (Failure Risk), and
Outage Cause, with explicit exposure validation and zero-division safeguards.
================================================================================
"""

from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import os
import pandas as pd
import numpy as np


# Standard Default Column Names
DEFAULT_ASSET_TYPE_COL = "Asset_Type"
DEFAULT_MANUFACTURER_COL = "Manufacturer"
DEFAULT_SEVERITY_COL = "Failure_Risk"
DEFAULT_CAUSE_COL = "Outage_Cause"
DEFAULT_OUTAGE_ID_COL = "Outage_ID"
DEFAULT_ASSET_ID_COL = "Asset_ID"

UNKNOWN_CATEGORY = "Unknown"

# Default benchmark dataset location
DEFAULT_BENCHMARK_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "Smart_Grid_Asset_Management_50000.csv"
)

# Known exposure candidate columns (used to detect if valid denominator exists in data)
EXPOSURE_CANDIDATE_COLUMNS = [
    "Operating_Hours",
    "Exposure_Hours",
    "Asset_Population",
    "Installed_Count",
    "Operating_Years",
    "Component_Hours",
    "Exposure_Years",
]


@dataclass(frozen=True)
class DistributionItem:
    """
    Single category distribution metric.
    """
    category: str
    count: int
    percentage: float  # e.g., 20.34%

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class FailureRateResult:
    """
    Calculated equipment failure rate with explicit denominator units.
    Conforms to IEEE Std 493 reliability calculation standards.
    """
    group: str
    failure_count: int
    denominator: float
    denominator_unit: str
    failure_rate: float
    rate_description: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GroupDistribution:
    """
    Multi-dimensional distribution profile for a single category/group.
    Contains overall failure count, percentage of total dataset,
    and cross-distributions across all required dimensions.
    """
    group_dimension: str
    group_name: str
    count: int
    percentage_of_total: float
    by_severity: Dict[str, DistributionItem]
    by_manufacturer: Dict[str, DistributionItem]
    by_asset_type: Dict[str, DistributionItem]
    by_outage_cause: Dict[str, DistributionItem]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_dimension": self.group_dimension,
            "group_name": self.group_name,
            "count": self.count,
            "percentage_of_total": self.percentage_of_total,
            "by_severity": {k: v.to_dict() for k, v in self.by_severity.items()},
            "by_manufacturer": {k: v.to_dict() for k, v in self.by_manufacturer.items()},
            "by_asset_type": {k: v.to_dict() for k, v in self.by_asset_type.items()},
            "by_outage_cause": {k: v.to_dict() for k, v in self.by_outage_cause.items()},
        }


@dataclass(frozen=True)
class DatasetDistributionSummary:
    """
    Comprehensive failure distribution summary across the entire dataset.
    """
    total_records: int
    unique_assets: int
    unique_outages: int
    duplicates_dropped: int
    missing_handled_count: int
    has_valid_exposure_denominator: bool
    denominator_limitation_note: str
    by_asset_type: Dict[str, DistributionItem]
    by_manufacturer: Dict[str, DistributionItem]
    by_severity: Dict[str, DistributionItem]
    by_outage_cause: Dict[str, DistributionItem]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_records": self.total_records,
            "unique_assets": self.unique_assets,
            "unique_outages": self.unique_outages,
            "duplicates_dropped": self.duplicates_dropped,
            "missing_handled_count": self.missing_handled_count,
            "has_valid_exposure_denominator": self.has_valid_exposure_denominator,
            "denominator_limitation_note": self.denominator_limitation_note,
            "by_asset_type": {k: v.to_dict() for k, v in self.by_asset_type.items()},
            "by_manufacturer": {k: v.to_dict() for k, v in self.by_manufacturer.items()},
            "by_severity": {k: v.to_dict() for k, v in self.by_severity.items()},
            "by_outage_cause": {k: v.to_dict() for k, v in self.by_outage_cause.items()},
        }


class FailureDistributionEngine:
    """
    Engine for analyzing electrical equipment failure distributions across
    asset classes, OEM manufacturers, failure severity levels, and outage causes.

    Follows IEEE Std 493 / 1366 reliability principles.
    Immutability guaranteed: Does not mutate the input dataset.
    Thread-safe and supports in-memory precomputation for low-latency API integration.
    """

    DIMENSION_MAP = {
        "asset_type": DEFAULT_ASSET_TYPE_COL,
        "manufacturer": DEFAULT_MANUFACTURER_COL,
        "severity": DEFAULT_SEVERITY_COL,
        "outage_cause": DEFAULT_CAUSE_COL,
    }

    def __init__(
        self,
        data: Optional[Union[pd.DataFrame, str, Path]] = None,
        asset_type_col: str = DEFAULT_ASSET_TYPE_COL,
        manufacturer_col: str = DEFAULT_MANUFACTURER_COL,
        severity_col: str = DEFAULT_SEVERITY_COL,
        cause_col: str = DEFAULT_CAUSE_COL,
        outage_id_col: str = DEFAULT_OUTAGE_ID_COL,
        asset_id_col: str = DEFAULT_ASSET_ID_COL,
        deduplicate: bool = True,
        deduplicate_by: Optional[List[str]] = None,
    ):
        """
        Initialize the FailureDistributionEngine.

        Args:
            data: A pandas DataFrame or path to a CSV file. If None, tries DEFAULT_BENCHMARK_PATH.
            asset_type_col: Column name for asset type (e.g., 'Asset_Type').
            manufacturer_col: Column name for manufacturer (e.g., 'Manufacturer').
            severity_col: Column name for failure severity / risk (e.g., 'Failure_Risk').
            cause_col: Column name for outage cause (e.g., 'Outage_Cause').
            outage_id_col: Column name for unique outage ID.
            asset_id_col: Column name for unique asset ID.
            deduplicate: If True, deduplicates records based on `deduplicate_by` or `outage_id_col`.
            deduplicate_by: Explicit list of columns to check for duplicates.
        """
        self.asset_type_col = asset_type_col
        self.manufacturer_col = manufacturer_col
        self.severity_col = severity_col
        self.cause_col = cause_col
        self.outage_id_col = outage_id_col
        self.asset_id_col = asset_id_col

        self._dimension_cols = {
            "asset_type": self.asset_type_col,
            "manufacturer": self.manufacturer_col,
            "severity": self.severity_col,
            "outage_cause": self.cause_col,
        }

        # Load raw data safely
        raw_df = self._load_data(data)

        # Process and clean data without mutating original
        self._df, self.duplicates_dropped, self.missing_handled_count = self._clean_and_prepare(
            raw_df=raw_df,
            deduplicate=deduplicate,
            deduplicate_by=deduplicate_by,
        )

        # In-memory precomputed cache
        self._cache_1d: Dict[str, Dict[str, DistributionItem]] = {}
        self._cache_grouped: Dict[str, Dict[str, GroupDistribution]] = {}
        self._cache_cross_tabs: Dict[Tuple[str, str, Optional[str]], pd.DataFrame] = {}
        self._cached_summary: Optional[DatasetDistributionSummary] = None

    @classmethod
    def from_benchmark(
        cls,
        benchmark_path: Optional[Union[str, Path]] = None,
        **kwargs: Any,
    ) -> "FailureDistributionEngine":
        """Factory method to load the standard benchmark dataset."""
        path = benchmark_path or DEFAULT_BENCHMARK_PATH
        if not os.path.exists(path):
            raise FileNotFoundError(f"Benchmark dataset not found at: {path}")
        return cls(data=path, **kwargs)

    # -------------------------------------------------------------------------
    # Data Ingestion & Sanitization
    # -------------------------------------------------------------------------

    def _load_data(self, data: Optional[Union[pd.DataFrame, str, Path]]) -> pd.DataFrame:
        """Loads data from DataFrame or CSV path safely."""
        if data is None:
            if os.path.exists(DEFAULT_BENCHMARK_PATH):
                return pd.read_csv(DEFAULT_BENCHMARK_PATH)
            # Empty fallback
            return pd.DataFrame(
                columns=[
                    self.asset_type_col,
                    self.manufacturer_col,
                    self.severity_col,
                    self.cause_col,
                    self.outage_id_col,
                    self.asset_id_col,
                ]
            )

        if isinstance(data, (str, Path)):
            path_obj = Path(data)
            if not path_obj.exists():
                raise FileNotFoundError(f"Provided dataset file not found: {data}")
            return pd.read_csv(path_obj)

        if isinstance(data, pd.DataFrame):
            # Return shallow copy to protect caller's original DataFrame
            return data.copy()

        raise TypeError(f"Unsupported data source type: {type(data)}. Expected DataFrame, str, or Path.")

    def _clean_and_prepare(
        self,
        raw_df: pd.DataFrame,
        deduplicate: bool,
        deduplicate_by: Optional[List[str]],
    ) -> Tuple[pd.DataFrame, int, int]:
        """
        Cleans data: handles duplicates, missing values, and normalizes string types.
        Never mutates raw_df.
        """
        if raw_df.empty:
            return raw_df.copy(), 0, 0

        df = raw_df.copy()
        initial_len = len(df)
        duplicates_dropped = 0

        # 1. Deduplication
        if deduplicate:
            subset_cols: List[str] = []
            if deduplicate_by:
                subset_cols = [c for c in deduplicate_by if c in df.columns]
            elif self.outage_id_col in df.columns:
                subset_cols = [self.outage_id_col]

            if subset_cols:
                df = df.drop_duplicates(subset=subset_cols, keep="first")
                duplicates_dropped = initial_len - len(df)

        # 2. Missing & Unknown Values Handling
        missing_count = 0
        for dim_col in [self.asset_type_col, self.manufacturer_col, self.severity_col, self.cause_col]:
            if dim_col in df.columns:
                # Count NaNs / nulls
                null_mask = df[dim_col].isna() | (df[dim_col].astype(str).str.strip() == "")
                col_missing = int(null_mask.sum())
                if col_missing > 0:
                    missing_count += col_missing
                    df[dim_col] = df[dim_col].fillna(UNKNOWN_CATEGORY)
                    df.loc[df[dim_col].astype(str).str.strip() == "", dim_col] = UNKNOWN_CATEGORY
                # Ensure clean string representation
                df[dim_col] = df[dim_col].astype(str).str.strip()
            else:
                # If column is missing from dataset, populate with UNKNOWN_CATEGORY
                df[dim_col] = UNKNOWN_CATEGORY

        return df, duplicates_dropped, missing_count

    # -------------------------------------------------------------------------
    # Denominator & Exposure Inspection
    # -------------------------------------------------------------------------

    def check_exposure_denominator_availability(self) -> Tuple[bool, str]:
        """
        Inspects the dataset for valid asset population or operational exposure columns.

        Returns:
            Tuple of (has_valid_denominator: bool, explanation: str).
        """
        available_cols = set(self._df.columns)
        found_exposure_cols = [c for c in EXPOSURE_CANDIDATE_COLUMNS if c in available_cols]

        if found_exposure_cols:
            return (
                True,
                f"Valid exposure denominator candidate column(s) detected: {found_exposure_cols}."
            )

        # Check if Outage_ID or Asset_ID equals row count (every row is an incident)
        total_rows = len(self._df)
        has_outage_id = self.outage_id_col in available_cols
        outages_count = self._df[self.outage_id_col].nunique() if has_outage_id else 0

        note = (
            "No operational exposure hours or installed asset population denominator exists in "
            f"this dataset (Total records = {total_rows:,}, Outage IDs = {outages_count:,}). "
            "All rows represent recorded failure/outage incidents. In accordance with IEEE Std 493 "
            "and IEEE Std 1366 standards, record percentages indicate incident composition only and "
            "MUST NOT be reported as true equipment failure rates (λ). To calculate actual failure rates, "
            "an explicit external population or exposure denominator must be supplied."
        )
        return False, note

    # -------------------------------------------------------------------------
    # Core Distribution Calculations
    # -------------------------------------------------------------------------

    def _resolve_col_name(self, dimension: str) -> str:
        """Resolves alias dimension name to actual column name."""
        dim_lower = dimension.strip().lower()
        if dim_lower in self._dimension_cols:
            return self._dimension_cols[dim_lower]
        # Check direct column name
        if dimension in self._df.columns:
            return dimension
        raise ValueError(
            f"Unknown dimension: '{dimension}'. Valid dimensions are: "
            f"{list(self._dimension_cols.keys())} or columns {list(self._df.columns)}"
        )

    def get_dimension_distribution(self, dimension: str) -> Dict[str, DistributionItem]:
        """
        Calculates failure record counts and percentages for a single dimension.

        Args:
            dimension: One of 'asset_type', 'manufacturer', 'severity', 'outage_cause'
                       or an explicit column name.

        Returns:
            Dict mapping category name to DistributionItem(category, count, percentage).
        """
        dim_key = dimension.strip().lower()
        if dim_key in self._cache_1d:
            return self._cache_1d[dim_key]

        col = self._resolve_col_name(dimension)
        total_records = len(self._df)

        if total_records == 0:
            result = {}
            self._cache_1d[dim_key] = result
            return result

        counts = self._df[col].value_counts(dropna=False)
        result: Dict[str, DistributionItem] = {}

        for cat, cnt in counts.items():
            cat_str = str(cat)
            pct = round((float(cnt) / total_records) * 100.0, 4)
            result[cat_str] = DistributionItem(
                category=cat_str,
                count=int(cnt),
                percentage=pct,
            )

        self._cache_1d[dim_key] = result
        return result

    def get_grouped_distribution(self, group_by: str) -> Dict[str, GroupDistribution]:
        """
        Calculates multi-dimensional failure distributions grouped by the primary dimension.

        For each unique value in `group_by`, calculates:
          - Failure record count.
          - Percentage of total failure records.
          - Cross-distribution by severity.
          - Cross-distribution by manufacturer.
          - Cross-distribution by asset type.
          - Cross-distribution by outage cause.

        Args:
            group_by: One of 'asset_type', 'manufacturer', 'severity', 'outage_cause'.

        Returns:
            Dict mapping each group category name to a GroupDistribution instance.
        """
        group_key = group_by.strip().lower()
        if group_key in self._cache_grouped:
            return self._cache_grouped[group_key]

        primary_col = self._resolve_col_name(group_by)
        total_records = len(self._df)

        if total_records == 0:
            result = {}
            self._cache_grouped[group_key] = result
            return result

        grouped_dict: Dict[str, GroupDistribution] = {}
        unique_groups = self._df[primary_col].unique()

        # Sort for deterministic output
        unique_groups = sorted([str(g) for g in unique_groups])

        for group_val in unique_groups:
            sub_df = self._df[self._df[primary_col] == group_val]
            group_count = len(sub_df)
            group_pct = round((float(group_count) / total_records) * 100.0, 4)

            # Cross-distributions within this slice
            def _calc_sub_dist(col_name: str) -> Dict[str, DistributionItem]:
                if group_count == 0 or col_name not in sub_df.columns:
                    return {}
                c_counts = sub_df[col_name].value_counts(dropna=False)
                sub_res: Dict[str, DistributionItem] = {}
                for sub_cat, sub_cnt in c_counts.items():
                    sub_cat_str = str(sub_cat)
                    sub_pct = round((float(sub_cnt) / group_count) * 100.0, 4)
                    sub_res[sub_cat_str] = DistributionItem(
                        category=sub_cat_str,
                        count=int(sub_cnt),
                        percentage=sub_pct,
                    )
                return sub_res

            by_sev = _calc_sub_dist(self.severity_col)
            by_mfr = _calc_sub_dist(self.manufacturer_col)
            by_asset = _calc_sub_dist(self.asset_type_col)
            by_cause = _calc_sub_dist(self.cause_col)

            grouped_dict[group_val] = GroupDistribution(
                group_dimension=group_key,
                group_name=group_val,
                count=group_count,
                percentage_of_total=group_pct,
                by_severity=by_sev,
                by_manufacturer=by_mfr,
                by_asset_type=by_asset,
                by_outage_cause=by_cause,
            )

        self._cache_grouped[group_key] = grouped_dict
        return grouped_dict

    def cross_tabulate(
        self,
        dim1: str,
        dim2: str,
        normalize: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Generates a 2D contingency / cross-tabulation table between two dimensions.

        Args:
            dim1: Primary row dimension ('asset_type', 'manufacturer', 'severity', 'outage_cause').
            dim2: Column dimension ('asset_type', 'manufacturer', 'severity', 'outage_cause').
            normalize: Normalization mode:
                       - None: raw counts
                       - 'index': row percentages (sums to 100% across columns)
                       - 'columns': column percentages (sums to 100% down rows)
                       - 'all': percentage of total dataset
        """
        cache_key = (dim1.strip().lower(), dim2.strip().lower(), normalize)
        if cache_key in self._cache_cross_tabs:
            return self._cache_cross_tabs[cache_key].copy()

        col1 = self._resolve_col_name(dim1)
        col2 = self._resolve_col_name(dim2)

        if self._df.empty:
            empty_df = pd.DataFrame()
            self._cache_cross_tabs[cache_key] = empty_df
            return empty_df

        norm_arg: Any = False
        if normalize == "index":
            norm_arg = "index"
        elif normalize == "columns":
            norm_arg = "columns"
        elif normalize == "all":
            norm_arg = "all"

        ct = pd.crosstab(
            self._df[col1],
            self._df[col2],
            normalize=norm_arg,
        )

        if normalize in ["index", "columns", "all"]:
            ct = (ct * 100.0).round(4)

        self._cache_cross_tabs[cache_key] = ct
        return ct.copy()

    # -------------------------------------------------------------------------
    # Failure Rate Calculations
    # -------------------------------------------------------------------------

    def calculate_failure_rate(
        self,
        group_filter: Optional[Dict[str, str]] = None,
        denominator: Optional[float] = None,
        denominator_unit: str = "installed_assets",
    ) -> FailureRateResult:
        """
        Calculates the true equipment failure rate (λ) when a valid denominator is provided.

        Formula:
            λ = (Failure Count) / (Denominator)

        Args:
            group_filter: Optional filter dict, e.g. {'Asset_Type': 'Transformer'}.
            denominator: Total installed asset count, operating hours, or asset-years.
            denominator_unit: Descriptive unit, e.g. 'installed_assets', 'asset-years', 'operating_hours'.

        Raises:
            ValueError: If denominator is None, zero, or negative.
        """
        if denominator is None or denominator <= 0:
            has_denom, explanation = self.check_exposure_denominator_availability()
            raise ValueError(
                f"Cannot compute equipment failure rate without a valid positive denominator: {explanation}"
            )

        if group_filter:
            sub = self._df
            filter_desc_parts = []
            for k, v in group_filter.items():
                resolved_col = self._resolve_col_name(k)
                sub = sub[sub[resolved_col] == v]
                filter_desc_parts.append(f"{resolved_col}={v}")
            count = len(sub)
            group_name = ", ".join(filter_desc_parts)
        else:
            count = len(self._df)
            group_name = "Overall"

        rate = float(count) / float(denominator)
        rate_desc = f"{rate:.6f} failures per {denominator_unit}"

        return FailureRateResult(
            group=group_name,
            failure_count=count,
            denominator=float(denominator),
            denominator_unit=denominator_unit,
            failure_rate=rate,
            rate_description=rate_desc,
        )

    def calculate_batch_failure_rates(
        self,
        dimension: str,
        denominators: Dict[str, float],
        denominator_unit: str = "installed_assets",
    ) -> Dict[str, FailureRateResult]:
        """
        Calculates failure rates for all categories within a dimension given a mapping
        of category names to population/exposure denominators.

        Args:
            dimension: Dimension name (e.g. 'asset_type', 'manufacturer').
            denominators: Dict mapping category names to positive denominator floats.
            denominator_unit: Unit string.

        Returns:
            Dict mapping category name to FailureRateResult.
        """
        col = self._resolve_col_name(dimension)
        results: Dict[str, FailureRateResult] = {}

        for cat, denom in denominators.items():
            if denom <= 0:
                raise ValueError(f"Denominator for category '{cat}' must be positive, got {denom}")
            cat_count = int((self._df[col] == cat).sum())
            rate = float(cat_count) / float(denom)
            rate_desc = f"{rate:.6f} failures per {denominator_unit}"
            results[cat] = FailureRateResult(
                group=f"{col}={cat}",
                failure_count=cat_count,
                denominator=float(denom),
                denominator_unit=denominator_unit,
                failure_rate=rate,
                rate_description=rate_desc,
            )

        return results

    # -------------------------------------------------------------------------
    # Comprehensive Summary & Caching
    # -------------------------------------------------------------------------

    def get_summary(self) -> DatasetDistributionSummary:
        """
        Returns a complete, high-level summary of the dataset distributions across all
        primary dimensions, exposure status, and data cleanliness counts.
        """
        if self._cached_summary is not None:
            return self._cached_summary

        total_records = len(self._df)
        unique_assets = (
            self._df[self.asset_id_col].nunique()
            if self.asset_id_col in self._df.columns
            else total_records
        )
        unique_outages = (
            self._df[self.outage_id_col].nunique()
            if self.outage_id_col in self._df.columns
            else total_records
        )

        has_denom, denom_note = self.check_exposure_denominator_availability()

        by_asset = self.get_dimension_distribution("asset_type")
        by_mfr = self.get_dimension_distribution("manufacturer")
        by_sev = self.get_dimension_distribution("severity")
        by_cause = self.get_dimension_distribution("outage_cause")

        summary = DatasetDistributionSummary(
            total_records=total_records,
            unique_assets=unique_assets,
            unique_outages=unique_outages,
            duplicates_dropped=self.duplicates_dropped,
            missing_handled_count=self.missing_handled_count,
            has_valid_exposure_denominator=has_denom,
            denominator_limitation_note=denom_note,
            by_asset_type=by_asset,
            by_manufacturer=by_mfr,
            by_severity=by_sev,
            by_outage_cause=by_cause,
        )

        self._cached_summary = summary
        return summary

    def precompute_all(self) -> None:
        """
        Precomputes all 1D distributions, all grouped distributions, cross-tabulations,
        and summary into memory. Ensures subsequent API access responds in < 1ms.
        """
        dimensions = ["asset_type", "manufacturer", "severity", "outage_cause"]

        # Precompute 1D distributions
        for dim in dimensions:
            self.get_dimension_distribution(dim)

        # Precompute Grouped distributions
        for dim in dimensions:
            self.get_grouped_distribution(dim)

        # Precompute key cross-tabulations
        for d1 in dimensions:
            for d2 in dimensions:
                if d1 != d2:
                    self.cross_tabulate(d1, d2, normalize=None)
                    self.cross_tabulate(d1, d2, normalize="index")

        # Precompute overall summary
        self.get_summary()

    @property
    def dataframe(self) -> pd.DataFrame:
        """Returns a copy of the cleaned working DataFrame."""
        return self._df.copy()

    @property
    def total_records(self) -> int:
        """Total number of cleaned failure records in the dataset."""
        return len(self._df)
