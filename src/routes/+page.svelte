<div class="min-h-screen flex flex-col">
	<section class="hero-section relative flex flex-col min-h-[70vh]">
		<div class="hero-overlay hero-overlay--dark" aria-hidden="true"></div>
		<div class="hero-overlay hero-overlay--cream" aria-hidden="true"></div>
		<header class="relative z-10 px-6 py-5 sm:px-8 sm:py-6">
			<a href="/" class="inline-flex items-center gap-2 no-underline text-inherit">
				<span class="font-heading font-bold text-xl sm:text-2xl tracking-tight text-charcoal"
					>MetroMatch</span
				>
			</a>
		</header>

		<div class="relative z-10 flex-1 flex flex-col items-center justify-center px-6 sm:px-8 pb-16">
			<div class="w-full max-w-2xl mx-auto text-center">
				<h1
					class="font-hero font-bold text-4xl sm:text-5xl md:text-6xl leading-[1.1] tracking-tight text-charcoal mb-5"
				>
					Find the country that fits
					<span class="text-amber"><br /> your life</span>
				</h1>
				<p class="text-lg sm:text-xl text-slate max-w-xl mx-auto mb-10 leading-relaxed">
					Answer a few questions about your lifestyle, priorities, and goals. We’ll rank the best
					countries for you.
				</p>

				<div class="flex flex-col sm:flex-row gap-4 justify-center items-center">
					<a
						href="/questions"
						class="cta-primary inline-flex items-center justify-center gap-2 px-8 py-4 rounded-xl font-semibold text-lg transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber focus-visible:ring-offset-2"
					>
						Find your country
						<svg
							class="w-5 h-5"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M17 8l4 4m0 0l-4 4m4-4H3"
							/>
						</svg>
					</a>
				</div>
			</div>
		</div>
	</section>

	<main class="flex-1 flex flex-col items-center px-6 sm:px-8 pt-8 pb-20">
		<div class="w-full max-w-3xl mx-auto">
			<ul class="grid grid-cols-1 sm:grid-cols-3 gap-6 sm:gap-8 text-left">
				<li class="flex gap-4">
					<span
						class="shrink-0 w-10 h-10 rounded-lg bg-amber/15 text-amber flex items-center justify-center font-heading font-bold"
						aria-hidden="true"
						>1</span
					>
					<div>
						<h2 class="font-heading font-semibold text-charcoal mb-1">Quick quiz</h2>
						<p class="text-slate text-sm leading-relaxed">
							A short set of questions about what matters to you.
						</p>
					</div>
				</li>
				<li class="flex gap-4">
					<span
						class="shrink-0 w-10 h-10 rounded-lg bg-amber/15 text-amber flex items-center justify-center font-heading font-bold"
						aria-hidden="true"
						>2</span
					>
					<div>
						<h2 class="font-heading font-semibold text-charcoal mb-1">Personalized rank</h2>
						<p class="text-slate text-sm leading-relaxed">
							Countries scored and ordered to match your criteria.
						</p>
					</div>
				</li>
				<li class="flex gap-4">
					<span
						class="shrink-0 w-10 h-10 rounded-lg bg-amber/15 text-amber flex items-center justify-center font-heading font-bold"
						aria-hidden="true"
						>3</span
					>
					<div>
						<h2 class="font-heading font-semibold text-charcoal mb-1">Decide with clarity</h2>
						<p class="text-slate text-sm leading-relaxed">
							Use the list to explore, compare, and choose your next country.
						</p>
					</div>
				</li>
			</ul>
		</div>
	</main>

	<footer class="px-6 py-6 sm:px-8 border-t border-slate/15">
		<p class="text-slate text-sm text-center">
			MetroMatch — rank the best countries to live in for you.
		</p>
	</footer>
</div>

<style>
	.hero-section {
		background-image: url('/cities-bg.jpg');
		background-size: cover;
		background-position: center;
	}

	.hero-overlay {
		position: absolute;
		inset: 0;
		pointer-events: none;
	}

	.hero-overlay--dark {
		background-color: rgba(26, 26, 26, 0.4);
	}

	.hero-overlay--cream {
		background-color: rgba(250, 248, 245, 0.65);
	}

	.font-heading {
		font-family: 'Syne', system-ui, sans-serif;
	}

	.font-hero {
		font-family: 'Playfair Display', Georgia, serif;
	}

	.cta-primary {
		background-color: var(--color-amber);
		color: #fff;
		box-shadow: 0 4px 14px rgba(184, 134, 11, 0.35);
	}
	.cta-primary:hover {
		background-color: #9a7209;
		transform: translateY(-1px);
		box-shadow: 0 6px 20px rgba(184, 134, 11, 0.4);
	}
</style>
