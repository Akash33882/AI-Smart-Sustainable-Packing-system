# Frontend integration

The browser uses src/lib/api.ts for REST transport and DTO adaptation. Rankings, eligibility and sustainability calculations run on the backend. The Vite development proxy and built application both use same-origin /api by default. See the [shared contract](../INTEGRATION.md).
