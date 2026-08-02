<script lang="ts">
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/inter/800.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";
import "@fontsource/jetbrains-mono/600.css";
import favicon from "$lib/assets/favicon.svg";

let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" href="/favicon.ico" sizes="48x48" />
	<link rel="icon" href={favicon} type="image/svg+xml" />
	<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
	<link rel="manifest" href="/site.webmanifest" />
	<meta name="theme-color" content="#080e16" />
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
