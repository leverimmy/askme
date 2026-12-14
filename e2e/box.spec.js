import { expect, test } from "@playwright/test";

const source = "**欧拉公式**\n\n令 $x=\\pi$，那么\n\n$$e^{i\\pi}+1=0$$";

async function expectInlineMathToFit(markdown) {
  await expect(markdown.locator(".katex")).toBeVisible();
  const overflow = await markdown.evaluate(async (element) => {
    await document.fonts.ready;
    return element.scrollHeight - element.clientHeight;
  });
  expect(overflow).toBe(0);
}

test("the homepage shows the owner and links to login", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".site-title")).toHaveText("Clever_Jimmy 的提问箱");
  await expect(page.locator(".hero h2")).toHaveText("Clever_Jimmy");
  await expect(page.locator(".tabs")).toHaveCount(0);
  await expect(page.locator(".editor")).toHaveCount(0);
  await page.getByRole("link", { name: "登录", exact: true }).click();
  await expect(page).toHaveURL(/\/login\/$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("登录");
});

test("the plus opens the editor and back restores the search", async ({ page }) => {
  await page.goto("/");
  const search = page.getByRole("searchbox");
  const ask = page.getByRole("link", { name: "匿名提问" });
  await search.fill("C++ 与数学");
  await search.press("Enter");
  await expect(page).toHaveURL(/q=/);
  const filters = new URLSearchParams({ q: "C++ 与数学" }).toString();
  await expect(ask).toHaveText("+");
  await ask.click();
  await expect(page).toHaveURL(/\/new\?/);
  await expect(page.locator(".editor .row").first()).toHaveText("匿名提问 显示预览");
  await expect(page.locator("#feed")).toHaveCount(0);
  await page.getByRole("link", { name: "← 返回" }).click();
  await expect(page).toHaveURL(
    (url) => url.pathname === "/" && url.searchParams.toString() === filters,
  );
  await expect(search).toHaveValue("C++ 与数学");
  await page.getByRole("link", { name: "清空搜索" }).click();
  await expect(page).toHaveURL("/");
  await expect(search).toHaveValue("");
});

test("the editor remembers the preview setting without posting drafts", async ({ page }) => {
  const requests = [];
  page.on("request", (request) => {
    if (request.method() === "POST") requests.push(request.url());
  });
  await page.goto("/new");
  const editor = page.getByRole("textbox", { name: "匿名提问" });
  const preview = page.locator("#preview");
  await expect(preview).toBeHidden();
  await editor.fill(source);
  await page.getByRole("button", { name: "显示预览" }).click();
  await expect(preview.locator(".katex")).toHaveCount(2);
  await expect(preview.locator("strong")).toHaveText("欧拉公式");
  const left = await editor.boundingBox();
  const right = await preview.boundingBox();
  expect(right.x).toBeGreaterThanOrEqual(left.x + left.width - 1);
  await page.reload();
  await expect(preview).toBeVisible();
  await page.getByRole("button", { name: "隐藏预览" }).click();
  await expect(preview).toBeHidden();
  expect(requests).toEqual([]);
});

test("opening syntax help and sharing the homepage keep the draft local", async ({ page }) => {
  await page.goto("/new");
  await page.evaluate(() => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: (text) => (window.copiedLink = text) },
    });
  });
  await page.locator("textarea").fill(source);
  await page.getByRole("button", { name: /语法帮助/ }).click();
  await expect(page.getByRole("dialog")).toContainText("行内公式");
  await page.getByRole("button", { name: "关闭" }).click();
  await page.getByRole("button", { name: "分享主页" }).click();
  await expect(page.getByRole("status")).toHaveText("链接已复制");
  expect(await page.evaluate(() => window.copiedLink)).toBe(new URL("/", page.url()).href);
  await expect(page.locator("textarea")).toHaveValue(source);
});

test("mobile preview stacks below the source and scrolls long math and code", async ({
  page,
}) => {
  for (const width of [320, 390]) {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/?q=数学");
    const ask = page.getByRole("link", { name: "匿名提问" });
    const button = await ask.boundingBox();
    const search = await page.getByRole("searchbox").boundingBox();
    expect(button.x + button.width).toBeLessThan(search.x);
    expect(Math.abs(button.y - search.y)).toBeLessThan(2);
    expect(await page.evaluate(() => document.body.scrollWidth)).toBe(width);
    await ask.click();
    const editor = page.locator("textarea");
    const formula = "$$" + "x+".repeat(150) + "1$$";
    const code = "a".repeat(120) + "\nline".repeat(20);
    await editor.fill(formula + "\n\n~~~\n" + code + "\n~~~");
    if (width === 320) await page.getByRole("button", { name: "显示预览" }).click();
    for (const block of [page.locator(".katex-display"), page.locator("#preview pre")]) {
      await expect(block).toBeVisible();
      expect(await block.evaluate((el) => el.scrollWidth > el.clientWidth)).toBe(true);
    }
    expect(
      await page.locator("#preview").evaluate((el) => el.scrollHeight > el.clientHeight),
    ).toBe(true);
    const top = await editor.boundingBox();
    const bottom = await page.locator("#preview").boundingBox();
    expect(bottom.y).toBeGreaterThanOrEqual(top.y + top.height);
    expect(await page.evaluate(() => document.body.scrollWidth)).toBe(width);
  }
});

test("only the owner sees a question until the answer is published", async ({
  page,
  browser,
}) => {
  await page.goto("/");
  await page.getByRole("link", { name: "匿名提问" }).click();
  await expect(page).toHaveURL(/\/new$/);
  await page.locator("textarea").fill(source);
  await page.getByRole("button", { name: "匿名发送" }).click();
  await expect(page).toHaveURL("/");
  await expect(page.getByRole("status")).toContainText("箱主回答后才会公开");
  await expect(page.locator(".question")).toHaveCount(0);
  await page.getByRole("searchbox").fill("欧拉");
  await page.getByRole("searchbox").press("Enter");
  await expect(page.locator(".empty")).toHaveText("没有找到相关问题");

  const owner = await browser.newPage();
  await owner.goto("/login/");
  await owner.locator("#id_username").fill("test-owner");
  await owner.locator("#id_password").fill(process.env.E2E_PASSWORD);
  await owner.getByRole("button", { name: "登录" }).click();
  await expect(owner).toHaveURL(/\/inbox\/$/);
  await expect(owner.locator(".tabs a")).toHaveText(["待回答 1", "已回答 0", "已隐藏 0"]);
  await expect(owner.locator(".question strong")).toHaveText("欧拉公式");
  await owner.getByRole("link", { name: /详情/ }).click();
  const permalink = owner.url();
  await expect(owner.locator(".question .katex")).toHaveCount(2);
  expect((await page.request.get(permalink)).status()).toBe(404);
  await owner.getByRole("link", { name: "← 返回收件箱" }).click();
  await owner.getByRole("link", { name: "回答", exact: true }).click();
  await owner.locator("textarea").fill("已测试成功。我还能写 $\\LaTeX$ 呢。");
  await owner.getByRole("button", { name: "显示预览" }).click();
  await expect(owner.locator("#preview .katex")).toBeVisible();
  await owner.getByRole("button", { name: "发布回答" }).click();
  await expect(owner).toHaveURL(permalink);
  await expectInlineMathToFit(owner.locator(".reply .markdown"));
  await page.reload();
  await expectInlineMathToFit(page.locator(".reply .markdown"));
  await page.getByRole("link", { name: /详情/ }).click();
  await expect(page).toHaveURL(permalink);
  await expect(page.locator(".question strong")).toHaveText("欧拉公式");
  await expect(page.locator(".moderation")).toHaveCount(0);
  await expect(page.getByRole("link", { name: /我也要提问/ })).toHaveAttribute("href", "/new");

  await owner.getByRole("link", { name: "编辑回答" }).click();
  await owner.locator("textarea").fill("编辑后的回答");
  await owner.getByRole("button", { name: "发布回答" }).click();
  await expect(owner.locator(".reply")).toContainText("编辑后的回答");
  await owner.getByRole("button", { name: "隐藏", exact: true }).click();
  await expect(owner).toHaveURL(/\/inbox\/answered\/$/);
  expect((await page.request.get(permalink)).status()).toBe(404);
  await owner.getByRole("link", { name: /已隐藏/ }).click();
  await expect(owner).toHaveURL(/\/inbox\/hidden\/$/);
  await owner.getByRole("button", { name: "恢复公开" }).click();
  await expect(owner.locator(".question")).toHaveCount(0);
  await page.goto(permalink);
  await expect(page.locator(".reply")).toContainText("编辑后的回答");
  await owner.goto(permalink);
  owner.once("dialog", (dialog) => dialog.dismiss());
  await owner.getByRole("button", { name: "删除" }).click();
  await expect(owner.locator(".reply")).toContainText("编辑后的回答");
  owner.once("dialog", (dialog) => dialog.accept());
  await owner.getByRole("button", { name: "删除" }).click();
  await expect(owner).toHaveURL(/\/inbox\//);
  expect((await page.request.get(permalink)).status()).toBe(404);
  await owner.getByRole("link", { name: "设置", exact: true }).click();
  await owner.setViewportSize({ width: 320, height: 700 });
  const form = await owner.locator(".account").boundingBox();
  const field = await owner.locator("#id_bio").boundingBox();
  expect(field.x + field.width).toBeLessThan(form.x + form.width);
  await owner.locator("#id_name").fill("箱主");
  await owner.locator("#id_is_open").uncheck();
  await owner.getByRole("button", { name: "保存设置" }).click();
  await expect(owner.locator(".hero")).toContainText("箱主");
  await page.goto("/");
  await expect(page.locator(".closed")).toBeVisible();
  await expect(page.getByRole("link", { name: "匿名提问" })).toHaveCount(0);
  await owner.goto("/settings/");
  await owner.getByRole("button", { name: "退出登录" }).click();
  await expect(owner.getByRole("link", { name: "登录", exact: true })).toBeVisible();
  await owner.close();
});
