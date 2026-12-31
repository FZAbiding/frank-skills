// Run after installing both the default and the project-scoped documentation skill.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = fileURLToPath(new URL('../', import.meta.url))
const docs = join(root, 'skills/frank-docs')
const original = join(root, 'skills/frank-visual-explainer')
const { chromium } = createRequire(join(docs, 'package.json'))('playwright-core')
const scratch = mkdtempSync(join(tmpdir(), 'frank-docs-'))
const template = readFileSync(join(original, 'templates/report.src.html'), 'utf8')
const adapted = readFileSync(join(docs, 'templates/report.src.html'), 'utf8')
const summary = adapted.replaceAll('示例实验报告', '入口迁移工作总结')
  .replace('在这组示例数据中，调整后的方案用时从 12 秒降到 8 秒。', '默认入口保留，项目试用可独立撤回。')
  .replace(/<figure>[\s\S]*?<\/figure>/, '<p>项目试用只增加 frank-docs，原版入口保持不变。</p>')
  .replace('两次示例测量使用同一输入与同一起止条件。', '验证项目目录与普通目录的技能发现范围。')
  .replace('两组均从任务开始计时，到任务完成时停止。', '在同一项目中安装、核对，再撤掉试用链接。')
const comparison = summary.replaceAll('入口迁移工作总结', '文档技能的安装范围对比')
  .replace('<p>项目试用只增加 frank-docs，原版入口保持不变。</p>',
    '<figure><div class="ve-table"><table><thead><tr><th>入口</th><th>范围</th></tr></thead><tbody>' +
    '<tr><td>frank-visual-explainer</td><td>用户目录</td></tr>' +
    '<tr><td>frank-docs</td><td>试点项目</td></tr></tbody></table></div><figcaption>新旧入口可以并存。</figcaption></figure>')

function render(skill, name, html) {
  const source = join(scratch, name + '.src.html')
  writeFileSync(source, html)
  const log = execFileSync(process.execPath, [join(skill, 'kit/render.mjs'), source],
    { cwd: scratch, encoding: 'utf8', timeout: 90000 })
  assert(!log.includes('✗'), log)
  return join(scratch, name + '.html')
}

let browser
try {
  const old = render(original, 'original', template)
  const chart = render(docs, '图表 #1', adapted)
  assert.deepEqual(readFileSync(old), readFileSync(chart), '迁移基线图表与原版不一致')
  const samples = [[chart, 'figure figcaption'], [render(docs, 'summary', summary), 'section p'],
    [render(docs, 'compare', comparison), 'table tbody tr']]
  browser = await chromium.launch()
  for (const [file, selector] of samples) {
    for (const width of [390, 1280]) {
      const page = await browser.newPage({ viewport: {width, height: 850} })
      page.setDefaultTimeout(5000)
      const errors = []
      page.on('pageerror', error => errors.push(error.message))
      await page.route(/^https?:/, route => route.abort())
      const uri = pathToFileURL(file)
      assert.equal(fileURLToPath(uri), file)
      await page.goto(uri.href, { waitUntil: 'domcontentloaded' })
      assert(await page.locator(selector).first().isVisible())
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
      const hashes = await page.locator('nav a').evaluateAll(nodes => nodes.map(a => a.hash))
      assert(hashes.length > 0)
      for (const hash of hashes) {
        if (width === 390) await page.locator('.report-menu > summary').click()
        await page.locator('nav a[href="' + hash + '"]').click()
        await page.waitForFunction(id => location.hash === id &&
          document.querySelector('nav a[aria-current]')?.hash === id, hash)
        assert.equal(await page.locator(hash).count(), 1)
        assert.equal(await page.locator('.report-menu').evaluate(el => el.open), width > 760)
      }
      assert.deepEqual(errors, [])
      console.log('通过', uri.pathname.split('/').pop(), width, hashes.length, '个锚点')
      await page.close()
    }
  }
} finally {
  await browser?.close()
  rmSync(scratch, { recursive: true, force: true })
}
