<script lang="ts">
import favicon from "$lib/assets/favicon.svg";

let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<link rel="preconnect" href="https://fonts.googleapis.com" />
	<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
	<link
		href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap"
		rel="stylesheet"
	/>
</svelte:head>

{@render children()}

<style>
	:global(:root) {
		--bg: oklch(16% 0.02 255);
		--surface: oklch(20% 0.02 255);
		--surface-alt: oklch(24% 0.02 255);
		--border: oklch(30% 0.02 255);
		--border-input: oklch(32% 0.02 255);
		--border-strong: oklch(40% 0.02 255);
		--border-dashed: oklch(34% 0.02 255);
		--text-primary: oklch(95% 0.01 255);
		--text-secondary: oklch(68% 0.02 255);
		--text-tertiary: oklch(60% 0.02 255);
		--node-grey: oklch(45% 0.02 255);
		--node-grey-connector: oklch(50% 0.02 255);
		--accent-red: oklch(58% 0.22 25);
		--accent-blue: oklch(58% 0.19 255);
		--accent-yellow: oklch(80% 0.18 95);
		--accent-yellow-text: oklch(20% 0.02 255);
	}

	:global(body) {
		margin: 0;
		background: var(--bg);
		color: var(--text-primary);
		font-family: "Inter", system-ui, sans-serif;
	}

	:global(*) {
		box-sizing: border-box;
	}

	:global(a) {
		color: oklch(72% 0.13 240);
	}

	:global(a:hover) {
		color: oklch(80% 0.13 240);
	}

	:global(input, select, button) {
		font-family: inherit;
	}

	:global(::selection) {
		background: oklch(58% 0.19 255 / 35%);
	}
</style>
