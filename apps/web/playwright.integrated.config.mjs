import {defineConfig} from "@playwright/test";
export default defineConfig({testDir:"./e2e-integrated",workers:1,timeout:30000,use:{baseURL:"http://127.0.0.1:3000",browserName:"chromium",launchOptions:{args:["--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"]}}});
