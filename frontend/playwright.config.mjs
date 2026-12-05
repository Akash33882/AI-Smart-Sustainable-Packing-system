import {defineConfig} from '@playwright/test';
export default defineConfig({
  testDir:'./e2e', workers:1, timeout:45000,
  use:{baseURL:process.env.ECOPACK_TEST_URL,channel:process.env.PLAYWRIGHT_CHANNEL||'chrome'}
});
