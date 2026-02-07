"""
Summary Narrator

Generates analytical summaries separating observed facts from interpretations.
This is the core component that ensures no speculation or causal claims.
"""

from typing import List, Optional, Tuple
import pandas as pd

from eda_narrator.schemas import (
    EDAConfig,
    DescriptiveStatsReport,
    DistributionReport,
    CorrelationReport,
    AnalyticalSummary,
    ObservedFact,
    Interpretation,
    Assumption,
    Limitation,
    InterpretationConfidence,
)
from eda_narrator.core.logging import EDALogger, get_logger


class SummaryNarrator:
    """
    Generates analytical summaries from EDA results.
    
    KEY PRINCIPLES:
    1. Every claim must reference a specific statistic
    2. Clear separation between observed facts and interpretations
    3. No causal claims (correlation ≠ causation)
    4. No storytelling or marketing language
    5. Explicit assumptions and limitations
    """
    
    def __init__(self, logger: Optional[EDALogger] = None):
        """
        Initialize the narrator.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger or get_logger()
    
    def generate_summary(
        self,
        df: pd.DataFrame,
        config: EDAConfig,
        descriptive_report: Optional[DescriptiveStatsReport],
        distribution_report: Optional[DistributionReport],
        correlation_report: Optional[CorrelationReport],
        dataset_name: Optional[str] = None
    ) -> AnalyticalSummary:
        """
        Generate analytical summary from all reports.
        
        Args:
            df: Original DataFrame
            config: EDA configuration used
            descriptive_report: Descriptive statistics report
            distribution_report: Distribution diagnostics report
            correlation_report: Correlation analysis report
            dataset_name: Optional dataset name
            
        Returns:
            AnalyticalSummary with facts, interpretations, and limitations
        """
        start = self.logger.computation_start("summary_generation")
        
        # Collect observed facts
        facts = []
        
        if descriptive_report:
            facts.extend(self._facts_from_descriptive(descriptive_report))
        
        if distribution_report:
            facts.extend(self._facts_from_distribution(distribution_report))
        
        if correlation_report:
            facts.extend(self._facts_from_correlation(correlation_report))
        
        # Generate interpretations based on facts
        interpretations = self._generate_interpretations(
            facts, descriptive_report, distribution_report, correlation_report
        )
        
        # Define assumptions
        assumptions = self._define_assumptions(df, config)
        
        # Define limitations
        limitations = self._define_limitations(df, config)
        
        # Extract key findings
        key_findings = self._extract_key_findings(
            descriptive_report, distribution_report, correlation_report
        )
        
        # Build scope description
        scope = self._build_scope_description(config)
        
        summary = AnalyticalSummary(
            dataset_name=dataset_name,
            analysis_scope=scope,
            observed_facts=facts,
            interpretations=interpretations,
            assumptions=assumptions,
            limitations=limitations,
            key_findings=key_findings,
        )
        
        self.logger.computation_end(
            "summary_generation",
            start,
            facts_count=len(facts),
            interpretations_count=len(interpretations)
        )
        
        return summary
    
    def _facts_from_descriptive(
        self,
        report: DescriptiveStatsReport
    ) -> List[ObservedFact]:
        """Extract observed facts from descriptive statistics."""
        facts = []
        
        # Dataset-level facts
        facts.append(ObservedFact(
            category="descriptive",
            statement=f"Dataset contains {report.total_rows} rows and {report.total_columns} columns",
            statistic_reference="row_count, column_count",
            statistic_value={"rows": report.total_rows, "columns": report.total_columns},
            column=None
        ))
        
        facts.append(ObservedFact(
            category="descriptive",
            statement=f"Column composition: {report.numeric_column_count} numeric, "
                      f"{report.categorical_column_count} categorical, "
                      f"{report.datetime_column_count} datetime, "
                      f"{report.boolean_column_count} boolean",
            statistic_reference="column_type_counts",
            statistic_value={
                "numeric": report.numeric_column_count,
                "categorical": report.categorical_column_count,
                "datetime": report.datetime_column_count,
                "boolean": report.boolean_column_count
            },
            column=None
        ))
        
        # Per-column facts for numeric columns
        for stats in report.numeric_stats:
            if stats.missing_percentage > 0:
                facts.append(ObservedFact(
                    category="descriptive",
                    statement=f"Column '{stats.column}' has {stats.missing_percentage}% missing values",
                    statistic_reference="missing_percentage",
                    statistic_value=stats.missing_percentage,
                    column=stats.column
                ))
            
            # Report high variability
            if stats.coefficient_of_variation and stats.coefficient_of_variation > 100:
                facts.append(ObservedFact(
                    category="descriptive",
                    statement=f"Column '{stats.column}' exhibits high relative variability "
                              f"(CV = {stats.coefficient_of_variation}%)",
                    statistic_reference="coefficient_of_variation",
                    statistic_value=stats.coefficient_of_variation,
                    column=stats.column
                ))
            
            self.logger.fact_observed(
                category="descriptive",
                statement=f"Column '{stats.column}': mean={stats.mean:.4f}, std={stats.std:.4f}",
                statistic=f"mean={stats.mean}, std={stats.std}"
            )
        
        # Categorical entropy insights
        for stats in report.categorical_stats:
            if stats.entropy is not None and stats.unique_count > 1:
                # Log entropy as a fact about diversity
                max_entropy = stats.entropy  # Will be compared to log2(unique_count)
                facts.append(ObservedFact(
                    category="descriptive",
                    statement=f"Column '{stats.column}' has Shannon entropy of {stats.entropy:.4f} "
                              f"with {stats.unique_count} unique values",
                    statistic_reference="entropy, unique_count",
                    statistic_value={"entropy": stats.entropy, "unique_count": stats.unique_count},
                    column=stats.column
                ))
        
        return facts
    
    def _facts_from_distribution(
        self,
        report: DistributionReport
    ) -> List[ObservedFact]:
        """Extract observed facts from distribution diagnostics."""
        facts = []
        
        # Summary fact
        facts.append(ObservedFact(
            category="distribution",
            statement=f"Out of {report.columns_analyzed} numeric columns analyzed, "
                      f"{report.columns_approximately_normal} passed normality test at α={report.alpha_level}",
            statistic_reference="normality_test_summary",
            statistic_value={
                "analyzed": report.columns_analyzed,
                "normal": report.columns_approximately_normal,
                "alpha": report.alpha_level
            },
            column=None
        ))
        
        # Per-column facts
        for diag in report.diagnostics:
            # Skewness facts
            if abs(diag.skewness) > 0.5:
                direction = "right" if diag.skewness > 0 else "left"
                facts.append(ObservedFact(
                    category="distribution",
                    statement=f"Column '{diag.column}' is skewed to the {direction} "
                              f"(skewness = {diag.skewness:.4f})",
                    statistic_reference="skewness",
                    statistic_value=diag.skewness,
                    column=diag.column
                ))
            
            # Kurtosis facts
            if abs(diag.kurtosis) > 1:
                tail_desc = "heavier" if diag.kurtosis > 0 else "lighter"
                facts.append(ObservedFact(
                    category="distribution",
                    statement=f"Column '{diag.column}' has {tail_desc} tails than normal "
                              f"(excess kurtosis = {diag.kurtosis:.4f})",
                    statistic_reference="kurtosis",
                    statistic_value=diag.kurtosis,
                    column=diag.column
                ))
            
            self.logger.fact_observed(
                category="distribution",
                statement=f"Column '{diag.column}': skewness={diag.skewness:.4f}",
                statistic=f"skewness={diag.skewness}"
            )
        
        return facts
    
    def _facts_from_correlation(
        self,
        report: CorrelationReport
    ) -> List[ObservedFact]:
        """Extract observed facts from correlation analysis."""
        facts = []
        
        if report.columns_analyzed < 2:
            facts.append(ObservedFact(
                category="correlation",
                statement="Correlation analysis not performed (fewer than 2 numeric columns)",
                statistic_reference="columns_analyzed",
                statistic_value=report.columns_analyzed,
                column=None
            ))
            return facts
        
        # Summary fact
        facts.append(ObservedFact(
            category="correlation",
            statement=f"Analyzed {report.columns_analyzed} numeric columns using "
                      f"{report.method.value} correlation",
            statistic_reference="correlation_method, columns_analyzed",
            statistic_value={
                "method": report.method.value,
                "columns": report.columns_analyzed
            },
            column=None
        ))
        
        # Strong correlations (note: no causal language!)
        for pair in report.strong_correlations:
            facts.append(ObservedFact(
                category="correlation",
                statement=f"Strong {pair.direction} association between '{pair.column_1}' and "
                          f"'{pair.column_2}' (r = {pair.correlation:.4f})",
                statistic_reference="correlation_coefficient",
                statistic_value=pair.correlation,
                column=f"{pair.column_1}, {pair.column_2}"
            ))
            
            self.logger.fact_observed(
                category="correlation",
                statement=f"Strong correlation: {pair.column_1} vs {pair.column_2}",
                statistic=f"r={pair.correlation}"
            )
        
        # Note count of moderate correlations
        if len(report.moderate_correlations) > 0:
            facts.append(ObservedFact(
                category="correlation",
                statement=f"Found {len(report.moderate_correlations)} moderate correlations "
                          f"(|r| between {report.moderate_threshold} and {report.strong_threshold})",
                statistic_reference="moderate_correlation_count",
                statistic_value=len(report.moderate_correlations),
                column=None
            ))
        
        return facts
    
    def _generate_interpretations(
        self,
        facts: List[ObservedFact],
        descriptive: Optional[DescriptiveStatsReport],
        distribution: Optional[DistributionReport],
        correlation: Optional[CorrelationReport]
    ) -> List[Interpretation]:
        """Generate interpretations based on observed facts."""
        interpretations = []
        
        # Interpretation of correlation findings
        if correlation and len(correlation.strong_correlations) > 0:
            fact_refs = [
                f.statement for f in facts 
                if f.category == "correlation" and "Strong" in f.statement
            ]
            
            if fact_refs:
                interpretations.append(Interpretation(
                    statement=(
                        "The strong statistical associations observed may warrant further "
                        "investigation to understand the underlying mechanisms, though "
                        "correlation alone does not establish causal relationships"
                    ),
                    supporting_facts=fact_refs[:3],  # Reference up to 3 facts
                    confidence=InterpretationConfidence.MEDIUM,
                    caveats=[
                        "Correlation does not imply causation",
                        "Third-variable confounding cannot be ruled out from EDA alone",
                        "Sample may not be representative of population"
                    ]
                ))
        
        # Interpretation of distribution findings
        if distribution and distribution.columns_skewed > 0:
            fact_refs = [
                f.statement for f in facts 
                if f.category == "distribution" and "skewed" in f.statement.lower()
            ]
            
            if fact_refs:
                interpretations.append(Interpretation(
                    statement=(
                        "Non-symmetric distributions were observed in some columns, which "
                        "may impact the validity of parametric statistical methods that "
                        "assume normality"
                    ),
                    supporting_facts=fact_refs[:3],
                    confidence=InterpretationConfidence.HIGH,
                    caveats=[
                        "Central Limit Theorem may mitigate this with large sample sizes",
                        "Transformation may address skewness if needed"
                    ]
                ))
        
        # Interpretation of high missing data
        high_missing_facts = [
            f for f in facts 
            if f.category == "descriptive" and "missing" in f.statement.lower()
            and f.statistic_value and (isinstance(f.statistic_value, (int, float)) and f.statistic_value > 20)
        ]
        
        if high_missing_facts:
            interpretations.append(Interpretation(
                statement=(
                    "Substantial missing data was observed in some columns, which may "
                    "introduce bias or reduce statistical power in downstream analyses"
                ),
                supporting_facts=[f.statement for f in high_missing_facts[:3]],
                confidence=InterpretationConfidence.HIGH,
                caveats=[
                    "Missing data mechanism (MCAR, MAR, MNAR) is unknown from EDA alone",
                    "Appropriate handling depends on analysis objectives"
                ]
            ))
        
        for interp in interpretations:
            self.logger.interpretation_generated(
                statement=interp.statement,
                confidence=interp.confidence.value,
                supporting_facts=len(interp.supporting_facts)
            )
        
        return interpretations
    
    def _define_assumptions(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> List[Assumption]:
        """Define explicit assumptions made during analysis."""
        assumptions = [
            Assumption(
                assumption="Data is correctly formatted and loaded",
                rationale="The agent assumes file parsing produced accurate representation of source data",
                impact="Parsing errors would propagate to all computed statistics"
            ),
            Assumption(
                assumption="Numeric columns represent continuous or discrete measurements",
                rationale="Statistical measures assume valid numeric interpretation",
                impact="Encoded categorical values treated as numeric would yield misleading statistics"
            ),
            Assumption(
                assumption="Observations are independent",
                rationale="Standard EDA methods assume no autocorrelation or clustering",
                impact="Time series or clustered data may require specialized methods"
            ),
        ]
        
        # Normality test specific assumption
        if config.compute_distribution:
            assumptions.append(Assumption(
                assumption=f"Sample size is sufficient for {config.normality_test.value} test",
                rationale="Normality tests have sample size requirements for valid inference",
                impact="Small samples may have insufficient power to detect non-normality"
            ))
        
        return assumptions
    
    def _define_limitations(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> List[Limitation]:
        """Define explicit limitations of the analysis."""
        limitations = [
            Limitation(
                limitation="EDA is descriptive, not inferential or causal",
                mitigation="Use EDA findings to inform hypothesis generation, not to draw conclusions"
            ),
            Limitation(
                limitation="No visualization generated in this analysis",
                mitigation="Consider visual inspection of distributions and relationships separately"
            ),
            Limitation(
                limitation="Categorical correlations not computed (numeric only)",
                mitigation="Use chi-squared tests or Cramér's V for categorical associations"
            ),
            Limitation(
                limitation="Multivariate relationships not assessed",
                mitigation="Consider PCA, factor analysis, or partial correlations for multivariate patterns"
            ),
        ]
        
        # Data-specific limitations
        if len(df) < 30:
            limitations.append(Limitation(
                limitation=f"Small sample size (n={len(df)}) limits statistical reliability",
                mitigation="Interpret findings with caution; larger samples may yield different results"
            ))
        
        if len(df) > 100000:
            limitations.append(Limitation(
                limitation="Large dataset may include rare subgroups not well-characterized by summary statistics",
                mitigation="Consider stratified or segmented analysis"
            ))
        
        return limitations
    
    def _extract_key_findings(
        self,
        descriptive: Optional[DescriptiveStatsReport],
        distribution: Optional[DistributionReport],
        correlation: Optional[CorrelationReport]
    ) -> List[str]:
        """Extract top-level key findings."""
        findings = []
        
        if descriptive:
            findings.append(
                f"Dataset shape: {descriptive.total_rows} rows × {descriptive.total_columns} columns"
            )
            
            # High missing data columns
            high_missing = [
                s for s in descriptive.numeric_stats 
                if s.missing_percentage > 20
            ]
            if high_missing:
                findings.append(
                    f"{len(high_missing)} column(s) have >20% missing values"
                )
        
        if distribution:
            findings.append(
                f"{distribution.columns_approximately_normal}/{distribution.columns_analyzed} "
                f"numeric columns approximately normally distributed (α={distribution.alpha_level})"
            )
        
        if correlation and len(correlation.strong_correlations) > 0:
            findings.append(
                f"{len(correlation.strong_correlations)} strong correlation(s) detected "
                f"(|r| ≥ {correlation.strong_threshold})"
            )
            
            # Report the strongest correlation
            strongest = correlation.strong_correlations[0]
            findings.append(
                f"Strongest association: {strongest.column_1} ↔ {strongest.column_2} "
                f"(r = {strongest.correlation:.3f})"
            )
        
        return findings[:10]  # Max 10 key findings
    
    def _build_scope_description(self, config: EDAConfig) -> str:
        """Build description of analysis scope."""
        components = []
        
        if config.compute_descriptive:
            components.append("descriptive statistics")
        if config.compute_distribution:
            components.append("distribution diagnostics")
        if config.compute_correlation:
            components.append(f"{config.correlation_method.value} correlation analysis")
        
        return f"Exploratory data analysis including: {', '.join(components)}"
