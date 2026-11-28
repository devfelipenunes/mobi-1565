import {defineConfig} from "@playwright/test";
export default defineConfig({
  testDir:"./e2e",
  workers:1,
  timeout:30000,
  use:{baseURL:"http://127.0.0.1:3000",browserName:"chromium",launchOptions:{args:["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"]}},
  webServer:{command:"npm run start -- --hostname 127.0.0.1 --port 3000",url:"http://127.0.0.1:3000/api/health",reuseExistingServer:false,timeout:60000,env:{MOBILITY_API_ORIGIN:""}},
});
