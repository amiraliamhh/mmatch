import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { json } from '@sveltejs/kit';
import { toFlagCode } from '$lib/country-code-map';
import type { RequestHandler } from './$types';

type MetricKey =
	| 'economic'
	| 'cost'
	| 'housing'
	| 'safety'
	| 'healthcare'
	| 'education'
	| 'environment'
	| 'climate'
	| 'mobility'
	| 'tax';

type ResponseItem = {
	questionId: string;
	optionCode: string;
};

type CountryRecord = {
	countryCode: string;
	countryName: string;
	metrics: Partial<Record<MetricKey, number>>;
};

type MetricBreakdown = {
	rawValue: number | null;
	resolvedValue: number;
	weight: number;
	weightedContribution: number;
	usedGlobalFallback: boolean;
};

const metricFiles: Record<MetricKey, string> = {
	economic: '1-economic-opportunity.csv',
	cost: '2-cost-of-living.csv',
	housing: '3-property-prices.csv',
	safety: '4-safety-index.csv',
	healthcare: '5-health-index.csv',
	education: '6-education-index.csv',
	environment: '7-environment-index.csv',
	climate: '8-climate-index.csv',
	mobility: '9-air-passengers-per-capita-index.csv',
	tax: '10-tax-index.csv'
};

const expectedQuestionIds = [
	'life_stage',
	'family_situation',
	'budget_sensitivity',
	'career_growth',
	'daily_environment',
	'travel_frequency',
	'healthcare_usage'
] as const;

let countriesCache: Promise<CountryRecord[]> | null = null;

function parseCsv(content: string): string[][] {
	const rows: string[][] = [];
	let row: string[] = [];
	let cell = '';
	let inQuotes = false;

	for (let i = 0; i < content.length; i += 1) {
		const char = content[i];
		const nextChar = content[i + 1];

		if (char === '"') {
			if (inQuotes && nextChar === '"') {
				cell += '"';
				i += 1;
				continue;
			}
			inQuotes = !inQuotes;
			continue;
		}

		if (char === ',' && !inQuotes) {
			row.push(cell.trim());
			cell = '';
			continue;
		}

		if ((char === '\n' || char === '\r') && !inQuotes) {
			if (char === '\r' && nextChar === '\n') {
				i += 1;
			}
			row.push(cell.trim());
			const hasAnyValue = row.some((value) => value.length > 0);
			if (hasAnyValue) {
				rows.push(row);
			}
			row = [];
			cell = '';
			continue;
		}

		cell += char;
	}

	if (cell.length > 0 || row.length > 0) {
		row.push(cell.trim());
		const hasAnyValue = row.some((value) => value.length > 0);
		if (hasAnyValue) {
			rows.push(row);
		}
	}

	return rows;
}

function parseScore(raw: string | undefined): number | null {
	if (!raw || raw === 'N/A') {
		return null;
	}

	const parsed = Number(raw);
	return Number.isFinite(parsed) ? parsed : null;
}

function round(value: number, decimals = 4): number {
	const factor = 10 ** decimals;
	return Math.round(value * factor) / factor;
}

function initWeights(): Record<MetricKey, number> {
	return {
		economic: 1,
		cost: 1,
		housing: 1,
		safety: 1,
		healthcare: 1,
		education: 1,
		environment: 1,
		climate: 1,
		mobility: 1,
		tax: 1
	};
}

function applyMultiplier(weights: Record<MetricKey, number>, metric: MetricKey, value: number) {
	weights[metric] *= value;
}

function applyQuestionnaireAdjustments(
	weights: Record<MetricKey, number>,
	responseByQuestion: Map<string, string>
) {
	const lifeStage = responseByQuestion.get('life_stage');
	if (lifeStage === 'student') {
		applyMultiplier(weights, 'education', 1.35);
		applyMultiplier(weights, 'cost', 1.25);
		applyMultiplier(weights, 'housing', 1.15);
		applyMultiplier(weights, 'tax', 0.85);
	} else if (lifeStage === 'early_career_professional') {
		applyMultiplier(weights, 'economic', 1.3);
		applyMultiplier(weights, 'tax', 1.15);
		applyMultiplier(weights, 'mobility', 1.15);
	} else if (lifeStage === 'established_professional') {
		applyMultiplier(weights, 'economic', 1.25);
		applyMultiplier(weights, 'tax', 1.25);
		applyMultiplier(weights, 'healthcare', 1.1);
	} else if (lifeStage === 'retired') {
		applyMultiplier(weights, 'healthcare', 1.4);
		applyMultiplier(weights, 'environment', 1.25);
		applyMultiplier(weights, 'climate', 1.25);
		applyMultiplier(weights, 'economic', 0.8);
	}

	const family = responseByQuestion.get('family_situation');
	if (family === 'single') {
		applyMultiplier(weights, 'economic', 1.15);
		applyMultiplier(weights, 'mobility', 1.15);
		applyMultiplier(weights, 'tax', 1.2);
	} else if (family === 'partnered_no_children') {
		applyMultiplier(weights, 'housing', 1.15);
		applyMultiplier(weights, 'safety', 1.1);
	} else if (family === 'young_children') {
		applyMultiplier(weights, 'safety', 1.35);
		applyMultiplier(weights, 'education', 1.4);
		applyMultiplier(weights, 'healthcare', 1.25);
		applyMultiplier(weights, 'housing', 1.25);
		applyMultiplier(weights, 'tax', 0.9);
	} else if (family === 'teenagers') {
		applyMultiplier(weights, 'education', 1.35);
		applyMultiplier(weights, 'safety', 1.25);
		applyMultiplier(weights, 'housing', 1.2);
	}

	const budget = responseByQuestion.get('budget_sensitivity');
	if (budget === 'not_concerned') {
		applyMultiplier(weights, 'cost', 0.8);
		applyMultiplier(weights, 'housing', 0.85);
	} else if (budget === 'somewhat_careful') {
		applyMultiplier(weights, 'cost', 1.15);
		applyMultiplier(weights, 'housing', 1.15);
	} else if (budget === 'very_budget_conscious') {
		applyMultiplier(weights, 'cost', 1.35);
		applyMultiplier(weights, 'housing', 1.35);
	}

	const career = responseByQuestion.get('career_growth');
	if (career === 'not_important') {
		applyMultiplier(weights, 'economic', 0.75);
	} else if (career === 'moderately_important') {
		applyMultiplier(weights, 'economic', 1.15);
		applyMultiplier(weights, 'mobility', 1.1);
	} else if (career === 'very_important') {
		applyMultiplier(weights, 'economic', 1.4);
		applyMultiplier(weights, 'mobility', 1.2);
		applyMultiplier(weights, 'tax', 1.15);
	}

	const environment = responseByQuestion.get('daily_environment');
	if (environment === 'quiet_relaxed') {
		applyMultiplier(weights, 'environment', 1.25);
		applyMultiplier(weights, 'climate', 1.15);
		applyMultiplier(weights, 'mobility', 0.9);
	} else if (environment === 'vibrant_busy') {
		applyMultiplier(weights, 'mobility', 1.25);
		applyMultiplier(weights, 'economic', 1.1);
		applyMultiplier(weights, 'environment', 0.9);
	}

	const travel = responseByQuestion.get('travel_frequency');
	if (travel === 'rarely') {
		applyMultiplier(weights, 'mobility', 0.85);
	} else if (travel === 'few_times_per_year') {
		applyMultiplier(weights, 'mobility', 1.15);
	} else if (travel === 'frequently') {
		applyMultiplier(weights, 'mobility', 1.35);
	}

	const healthcare = responseByQuestion.get('healthcare_usage');
	if (healthcare === 'rarely') {
		applyMultiplier(weights, 'healthcare', 0.85);
	} else if (healthcare === 'occasionally') {
		applyMultiplier(weights, 'healthcare', 1.1);
	} else if (healthcare === 'frequently') {
		applyMultiplier(weights, 'healthcare', 1.4);
	}
}

async function loadCountriesData(): Promise<CountryRecord[]> {
	const countries = new Map<string, CountryRecord>();
	const indexesDirectory = path.join(process.cwd(), 'data', 'countries', 'indexes');

	await Promise.all(
		(Object.keys(metricFiles) as MetricKey[]).map(async (metric) => {
			const content = await readFile(path.join(indexesDirectory, metricFiles[metric]), 'utf8');
			const rows = parseCsv(content);
			const header = rows[0] ?? [];
			const codeIndex = header.findIndex((column) => column.toLowerCase() === 'country code');
			const nameIndex = header.findIndex((column) => column.toLowerCase() === 'country name');
			const scoreIndex = header.findIndex((column) => column.toLowerCase() === 'score');

			for (const row of rows.slice(1)) {
				const countryCode = row[codeIndex];
				const countryName = row[nameIndex];
				const score = parseScore(row[scoreIndex]);

				if (!countryCode || !countryName) {
					continue;
				}

				const record = countries.get(countryCode) ?? {
					countryCode,
					countryName,
					metrics: {}
				};

				if (score !== null) {
					record.metrics[metric] = score;
				}

				countries.set(countryCode, record);
			}
		})
	);

	return [...countries.values()];
}

async function getCountriesData(): Promise<CountryRecord[]> {
	if (!countriesCache) {
		countriesCache = loadCountriesData();
	}
	return countriesCache;
}

function validateResponses(responses: ResponseItem[]): string | null {
	if (!Array.isArray(responses) || responses.length !== expectedQuestionIds.length) {
		return 'Expected a response for each questionnaire question.';
	}

	const seen = new Set<string>();
	for (const response of responses) {
		if (!response?.questionId || !response?.optionCode) {
			return 'Each response requires questionId and optionCode.';
		}
		seen.add(response.questionId);
	}

	for (const questionId of expectedQuestionIds) {
		if (!seen.has(questionId)) {
			return `Missing response for "${questionId}".`;
		}
	}

	return null;
}

export const POST: RequestHandler = async ({ request }) => {
	try {
		const body = await request.json();
		const responses = body?.responses as ResponseItem[] | undefined;
		if (!responses) {
			return json({ error: 'Request body must include a responses array.' }, { status: 400 });
		}

		const validationError = validateResponses(responses);
		if (validationError) {
			return json({ error: validationError }, { status: 400 });
		}

		const responseByQuestion = new Map<string, string>(
			responses.map((response) => [response.questionId, response.optionCode])
		);
		const weights = initWeights();
		applyQuestionnaireAdjustments(weights, responseByQuestion);

		const countries = await getCountriesData();
		const metrics = Object.keys(metricFiles) as MetricKey[];

		const globalAverages = {} as Record<MetricKey, number>;
		for (const metric of metrics) {
			const values = countries
				.map((country) => country.metrics[metric])
				.filter((value): value is number => value !== undefined);
			const total = values.reduce((sum, value) => sum + value, 0);
			globalAverages[metric] = values.length > 0 ? total / values.length : 0;
		}

		const rankedCountries = countries
			.map((country) => {
				let weightedScore = 0;
				let missingCount = 0;
				const metricBreakdown = {} as Record<MetricKey, MetricBreakdown>;

				for (const metric of metrics) {
					// Regional averages are not available in the current metric datasets, so global
					// averages are used as the fallback when a metric value is missing.
					const rawValue = country.metrics[metric];
					const usedGlobalFallback = rawValue === undefined;
					const resolvedValue = rawValue ?? globalAverages[metric];
					if (usedGlobalFallback) {
						missingCount += 1;
					}
					const weightedContribution = resolvedValue * weights[metric];
					weightedScore += weightedContribution;
					metricBreakdown[metric] = {
						rawValue: rawValue ?? null,
						resolvedValue: round(resolvedValue),
						weight: round(weights[metric], 6),
						weightedContribution: round(weightedContribution),
						usedGlobalFallback
					};
				}

				const missingRatio = missingCount / metrics.length;
				const confidenceMultiplier = Math.max(0.85, 1 - missingRatio * 0.15);
				const finalScore = weightedScore * confidenceMultiplier;

				return {
					countryCode: country.countryCode,
					flagCountryCode: toFlagCode(country.countryCode),
					countryName: country.countryName,
					finalScore: round(finalScore),
					score: round(weightedScore),
					confidenceMultiplier: round(confidenceMultiplier, 6),
					missingMetrics: missingCount,
					metricBreakdown
				};
			})
			.sort((a, b) => b.finalScore - a.finalScore)
			.slice(0, 5);

		return json({
			responses,
			weights,
			scoringBreakdown: {
				metrics,
				formula: 'finalScore = (sum(metricValue * rawWeight)) * confidenceMultiplier',
				fallbackStrategy: 'Missing metric values are replaced with the global average for that metric.',
				confidenceRule:
					'confidenceMultiplier = max(0.85, 1 - (missingMetrics / totalMetrics) * 0.15)',
				globalAverages: metrics.reduce(
					(accumulator, metric) => {
						accumulator[metric] = round(globalAverages[metric]);
						return accumulator;
					},
					{} as Record<MetricKey, number>
				)
			},
			countries: rankedCountries
		});
	} catch (error) {
		console.error(error);
		return json({ error: 'Failed to score questionnaire responses.' }, { status: 500 });
	}
};
