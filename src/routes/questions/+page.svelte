<script lang="ts">
	import 'country-flag-icons/3x2/flags.css';

	type QuestionOption = {
		code: string;
		label: string;
	};

	type Question = {
		id: string;
		prompt: string;
		options: QuestionOption[];
	};
	type RankedCountry = {
		countryCode: string;
		flagCountryCode: string;
		countryName: string;
		finalScore: number;
		score: number;
		confidenceMultiplier: number;
		missingMetrics: number;
		metricBreakdown: Record<
			string,
			{
				rawValue: number | null;
				resolvedValue: number;
				weight: number;
				weightedContribution: number;
				usedGlobalFallback: boolean;
			}
		>;
	};

	const questions: Question[] = [
		{
			id: 'life_stage',
			prompt: 'Which best describes your current life stage?',
			options: [
				{ code: 'student', label: '🎓 Student' },
				{ code: 'early_career_professional', label: '🚀 Early career professional' },
				{ code: 'established_professional', label: '💼 Established professional' },
				{ code: 'retired', label: '🌴 Retired' }
			]
		},
		{
			id: 'family_situation',
			prompt: 'What is your family situation?',
			options: [
				{ code: 'single', label: '🧍 Single' },
				{ code: 'partnered_no_children', label: '🫶 Married/Partnered, no children' },
				{ code: 'young_children', label: '🧸 Have young children (0–12)' },
				{ code: 'teenagers', label: '🎒 Have teenagers (13–18)' }
			]
		},
		{
			id: 'budget_sensitivity',
			prompt: 'How sensitive are you to your monthly budget?',
			options: [
				{ code: 'not_concerned', label: '😌 Not concerned' },
				{ code: 'somewhat_careful', label: '💳 Somewhat careful' },
				{ code: 'very_budget_conscious', label: '💰 Very budget-conscious' }
			]
		},
		{
			id: 'career_growth',
			prompt: 'How important is career growth in the next 5 years?',
			options: [
				{ code: 'not_important', label: '🧘 Not important' },
				{ code: 'moderately_important', label: '📈 Moderately important' },
				{ code: 'very_important', label: '🏆 Very important' }
			]
		},
		{
			id: 'daily_environment',
			prompt: 'What kind of daily environment do you prefer?',
			options: [
				{ code: 'quiet_relaxed', label: '🌿 Quiet and relaxed' },
				{ code: 'balanced', label: '⚖️ Balanced' },
				{ code: 'vibrant_busy', label: '🌆 Vibrant and busy' }
			]
		},
		{
			id: 'travel_frequency',
			prompt: 'How often do you expect to travel internationally?',
			options: [
				{ code: 'rarely', label: '🏠 Rarely' },
				{ code: 'few_times_per_year', label: '✈️ A few times per year' },
				{ code: 'frequently', label: '🌍 Frequently' }
			]
		},
		{
			id: 'healthcare_usage',
			prompt: 'How often do you expect to use healthcare services?',
			options: [
				{ code: 'rarely', label: '💪 Rarely' },
				{ code: 'occasionally', label: '🩺 Occasionally' },
				{ code: 'frequently', label: '🏥 Frequently' }
			]
		}
	];

	const ANSWERS_COUNT = questions.length;
	const SUBMIT_ENDPOINT = '/api/questionnaire';

	let currentIndex = $state(0);
	let selectedOptionCode = $state<string | null>(null);
	let answers = $state<(string | null)[]>(Array(ANSWERS_COUNT).fill(null));
	let isSubmitting = $state(false);
	let submitError = $state('');
	let submitSuccess = $state(false);
	let rankedCountries = $state<RankedCountry[]>([]);
	const metricOrder = [
		'economic',
		'cost',
		'housing',
		'safety',
		'healthcare',
		'education',
		'environment',
		'climate',
		'mobility',
		'tax'
	];

	const currentQuestion = $derived(questions[currentIndex]);
	const progressPercent = $derived(Math.round(((currentIndex + 1) / ANSWERS_COUNT) * 100));
	const canContinue = $derived(selectedOptionCode !== null);
	const isLastQuestion = $derived(currentIndex === ANSWERS_COUNT - 1);
	const topCountry = $derived(rankedCountries[0] ?? null);
	const remainingCountries = $derived(rankedCountries.slice(1));

	function syncSelectedOption() {
		selectedOptionCode = answers[currentIndex];
	}

	function selectOption(optionCode: string) {
		selectedOptionCode = optionCode;
		submitError = '';
	}

	function metricLabel(metric: string): string {
		const labels: Record<string, string> = {
			economic: 'Economic',
			cost: 'Cost of living',
			housing: 'Housing',
			safety: 'Safety',
			healthcare: 'Healthcare',
			education: 'Education',
			environment: 'Environment',
			climate: 'Climate',
			mobility: 'Mobility',
			tax: 'Tax'
		};
		return labels[metric] ?? metric;
	}

	function medalForRank(rank: number): string {
		if (rank === 1) return '🥇';
		if (rank === 2) return '🥈';
		if (rank === 3) return '🥉';
		return '';
	}

	function goBack() {
		if (currentIndex === 0 || isSubmitting) {
			return;
		}

		currentIndex -= 1;
		syncSelectedOption();
	}

	function goNext() {
		if (!canContinue || isSubmitting) {
			return;
		}

		answers[currentIndex] = selectedOptionCode;
		if (currentIndex < ANSWERS_COUNT - 1) {
			currentIndex += 1;
			syncSelectedOption();
		}
	}

	async function submitQuestionnaire() {
		if (!canContinue || isSubmitting) {
			return;
		}

		answers[currentIndex] = selectedOptionCode;
		const responses = answers.map((answerCode, index) => ({
			questionId: questions[index].id,
			optionCode: answerCode
		}));
		const hasMissingResponses = responses.some((response) => response.optionCode === null);
		if (hasMissingResponses) {
			submitError = 'Please answer all questions before submitting.';
			return;
		}

		isSubmitting = true;
		submitError = '';

		try {
			const response = await fetch(SUBMIT_ENDPOINT, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify({
					responses: responses.map((response) => ({
						questionId: response.questionId,
						optionCode: response.optionCode as string
					}))
				})
			});

			if (!response.ok) {
				throw new Error('Failed to submit questionnaire responses.');
			}

			const data = await response.json();
			rankedCountries = Array.isArray(data?.countries) ? data.countries : [];
			submitSuccess = true;
		} catch (error) {
			console.error(error);
			submitError = 'Could not submit your responses. Please try again.';
		} finally {
			isSubmitting = false;
		}
	}
</script>

<svelte:head>
	<title>Find your country — MetroMatch</title>
</svelte:head>

<div class="min-h-screen flex flex-col bg-cream">
	<header class="px-6 py-5 sm:px-8 sm:py-6">
		<a
			href="/"
			class="font-heading font-bold text-xl sm:text-2xl tracking-tight text-charcoal no-underline"
			>MetroMatch</a
		>
	</header>

	<main class="flex-1 flex flex-col items-center px-6 sm:px-8 pb-20">
		<div class="w-full max-w-2xl mx-auto">
			<div class="mb-8">
				<h1 class="font-heading font-bold text-xl sm:text-2xl text-charcoal mb-4">
					Answer a few questions to find countries that fit you best
				</h1>
				<div class="flex items-center justify-between text-sm text-slate mb-2">
					<span>Question {currentIndex + 1} of {ANSWERS_COUNT}</span>
					<span>{progressPercent}% complete</span>
				</div>
				<div class="h-2 w-full bg-slate/15 rounded-full overflow-hidden">
					<div
						class="h-full bg-amber transition-all duration-300"
						style={`width: ${progressPercent}%`}
						aria-hidden="true"
					></div>
				</div>
			</div>

			{#if submitSuccess}
				<div class="space-y-5">
					<div class="card p-7 sm:p-8">
						<h2 class="font-heading font-bold text-2xl sm:text-3xl text-charcoal mb-2">
							Your top country matches
						</h2>
						<p class="text-slate">Here are your 5 best matches based on your responses.</p>
					</div>

					{#if topCountry}
						<div class="card winner-card p-7 sm:p-8">
							<p class="text-amber font-semibold mb-3">#1 Match {medalForRank(1)}</p>
							<div class="flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-5 mb-5">
								<span
									class={`flag:${topCountry.flagCountryCode} country-flag country-flag--hero`}
									aria-label={`${topCountry.countryName} flag`}
								></span>
								<div>
									<h3 class="font-heading font-bold text-3xl sm:text-4xl text-charcoal">
										{topCountry.countryName}
									</h3>
									<p class="text-slate mt-1">Country code: {topCountry.countryCode}</p>
								</div>
							</div>

							<div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
								<div class="stat-pill">
									<span class="text-slate">Final score</span>
									<strong>{topCountry.finalScore.toFixed(2)}</strong>
								</div>
								<div class="stat-pill">
									<span class="text-slate">Base weighted score</span>
									<strong>{topCountry.score.toFixed(2)}</strong>
								</div>
								<div class="stat-pill">
									<span class="text-slate">Confidence</span>
									<strong>{(topCountry.confidenceMultiplier * 100).toFixed(1)}%</strong>
								</div>
							</div>
						</div>
					{/if}

					<div class="space-y-4">
						{#each remainingCountries as country, index}
							{@const rank = index + 2}
							<div class="card p-5 sm:p-6">
								<div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 mb-4">
									<div class="flex items-center gap-3">
										<span
											class={`flag:${country.flagCountryCode} country-flag`}
											aria-label={`${country.countryName} flag`}
										></span>
										<div>
											<p class="text-sm text-slate">
												#{rank}
												{#if rank <= 3}
													<span class="ml-1">{medalForRank(rank)}</span>
												{:else}
													<span class="ml-1 text-amber">Honorable mention</span>
												{/if}
											</p>
											<h3 class="font-heading text-xl font-bold text-charcoal">
												{country.countryName}
											</h3>
										</div>
									</div>
									<div class="text-sm text-slate">
										<div>Final score: {country.finalScore.toFixed(2)}</div>
										<div>Confidence: {(country.confidenceMultiplier * 100).toFixed(1)}%</div>
									</div>
								</div>

								<div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
									{#each metricOrder as metric}
										{#if country.metricBreakdown?.[metric]}
											<div class="metric-chip">
												<div class="font-medium text-charcoal">{metricLabel(metric)}</div>
												<div class="text-xs text-slate">
													Score {country.metricBreakdown[metric].resolvedValue.toFixed(1)} •
													Contribution {country.metricBreakdown[metric].weightedContribution.toFixed(2)}
													{#if country.metricBreakdown[metric].usedGlobalFallback}
														• fallback avg
													{/if}
												</div>
											</div>
										{/if}
									{/each}
								</div>
							</div>
						{/each}
					</div>

					<a
						href="/"
						class="inline-flex items-center gap-2 text-amber font-semibold hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-amber focus-visible:ring-offset-2 rounded"
					>
						← Back to home
					</a>
				</div>
			{:else}
				<div class="card p-7 sm:p-8">
					<p class="text-charcoal text-xl sm:text-2xl font-semibold mb-8">{currentQuestion.prompt}</p>

					<div class="space-y-3 mb-8">
						{#each currentQuestion.options as option}
							<button
								type="button"
								class="option-btn w-full text-left px-4 py-3 rounded-xl border transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber focus-visible:ring-offset-2"
								class:selected={selectedOptionCode === option.code}
								onclick={() => selectOption(option.code)}
								aria-pressed={selectedOptionCode === option.code}
							>
								{option.label}
							</button>
						{/each}
					</div>

					{#if submitError}
						<p class="text-red-700 text-sm mb-5">{submitError}</p>
					{/if}

					<div class="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3">
						<button
							type="button"
							class="btn-secondary px-5 py-2.5 rounded-lg font-medium disabled:opacity-50 disabled:cursor-not-allowed"
							onclick={goBack}
							disabled={currentIndex === 0 || isSubmitting}
						>
							Back
						</button>

						{#if isLastQuestion}
							<button
								type="button"
								class="btn-primary px-5 py-2.5 rounded-lg font-semibold text-white disabled:opacity-50 disabled:cursor-not-allowed"
								onclick={submitQuestionnaire}
								disabled={!canContinue || isSubmitting}
							>
								{isSubmitting ? 'Submitting...' : 'Submit responses'}
							</button>
						{:else}
							<button
								type="button"
								class="btn-primary px-5 py-2.5 rounded-lg font-semibold text-white disabled:opacity-50 disabled:cursor-not-allowed"
								onclick={goNext}
								disabled={!canContinue || isSubmitting}
							>
								Continue
							</button>
						{/if}
					</div>
				</div>
			{/if}
		</div>
	</main>
</div>

<style>
	.font-heading {
		font-family: 'Syne', system-ui, sans-serif;
	}

	.card {
		background-color: #fff;
		border: 1px solid rgba(74, 85, 104, 0.15);
		border-radius: 1rem;
		box-shadow: 0 8px 24px rgba(26, 26, 26, 0.06);
	}

	.winner-card {
		border-color: rgba(184, 134, 11, 0.35);
		box-shadow: 0 10px 30px rgba(184, 134, 11, 0.18);
	}

	.country-flag {
		display: inline-block;
		width: 52px;
		height: 34px;
		border-radius: 0.45rem;
		overflow: hidden;
		box-shadow: 0 2px 8px rgba(26, 26, 26, 0.18);
	}

	.country-flag--hero {
		width: 120px;
		height: 80px;
		border-radius: 0.7rem;
		box-shadow: 0 6px 18px rgba(26, 26, 26, 0.2);
	}

	.stat-pill {
		background: rgba(74, 85, 104, 0.07);
		border: 1px solid rgba(74, 85, 104, 0.12);
		padding: 0.65rem 0.75rem;
		border-radius: 0.75rem;
		display: flex;
		justify-content: space-between;
		gap: 0.7rem;
		align-items: center;
	}

	.metric-chip {
		background: rgba(74, 85, 104, 0.05);
		border: 1px solid rgba(74, 85, 104, 0.12);
		border-radius: 0.65rem;
		padding: 0.5rem 0.6rem;
	}

	.option-btn {
		background-color: #fff;
		border-color: rgba(74, 85, 104, 0.25);
		color: var(--color-charcoal);
		cursor: pointer;
	}

	.option-btn:hover {
		border-color: rgba(184, 134, 11, 0.7);
	}

	.option-btn.selected {
		background-color: rgba(184, 134, 11, 0.08);
		border-color: var(--color-amber);
	}

	.btn-primary {
		background-color: var(--color-amber);
	}

	.btn-primary:hover:enabled {
		background-color: #9a7209;
	}

	.btn-secondary {
		border: 1px solid rgba(74, 85, 104, 0.25);
		color: var(--color-charcoal);
	}
</style>
