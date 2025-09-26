"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.crawlPage = crawlPage;
exports.crawlMultiplePages = crawlMultiplePages;
exports.getCrawlerStats = getCrawlerStats;
const crawlee_1 = require("crawlee");
const logger_1 = require("./logger");
const db_1 = require("./db");
function validateURL(url) {
    try {
        const urlObj = new URL(url);
        return urlObj.protocol === 'http:' || urlObj.protocol === 'https:';
    }
    catch {
        return false;
    }
}
async function crawlPage(url) {
    if (!validateURL(url)) {
        throw new Error('Invalid URL format');
    }
    logger_1.logger.info(`Starting to crawl: ${url}`);
    let result = null;
    const crawler = new crawlee_1.PlaywrightCrawler({
        requestHandler: async ({ request, page, log }) => {
            log.info(`Processing ${request.loadedUrl}`);
            try {
                await page.waitForLoadState('networkidle', { timeout: 10000 });
                const title = await page.title() || '';
                const paragraphs = await page.$$eval('p', (elements) => {
                    return elements
                        .map(el => el.textContent?.trim())
                        .filter(text => text && text.length > 0)
                        .join(' ');
                });
                const content = paragraphs || '';
                const crawlResult = {
                    url: request.loadedUrl || request.url,
                    title,
                    content,
                    source: 'crawlee',
                    timestamp: new Date()
                };
                await (0, db_1.savePage)({
                    url: crawlResult.url,
                    title: crawlResult.title,
                    content: crawlResult.content,
                    source: crawlResult.source,
                    timestamp: crawlResult.timestamp
                });
                result = crawlResult;
                log.info(`Successfully crawled: ${request.loadedUrl}`);
            }
            catch (error) {
                log.error(`Error processing ${request.loadedUrl}: ${error}`);
                throw error;
            }
        },
        failedRequestHandler: async ({ request, log }) => {
            log.error(`Request ${request.url} failed too many times`);
        },
        maxRequestsPerCrawl: 1,
        requestHandlerTimeoutSecs: 30,
        launchContext: {
            launchOptions: {
                headless: true,
                timeout: 30000,
            },
        },
        maxRequestRetries: 2,
        maxConcurrency: 1,
    });
    try {
        await crawler.run([url]);
        if (!result) {
            throw new Error('No content extracted from the page');
        }
        logger_1.logger.info(`Crawl completed successfully for: ${url}`);
        return result;
    }
    catch (error) {
        logger_1.logger.error(`Crawl failed for ${url}: ${error}`);
        throw error;
    }
    finally {
        await crawler.teardown();
    }
}
async function crawlMultiplePages(urls) {
    const results = [];
    for (const url of urls) {
        try {
            const result = await crawlPage(url);
            if (result) {
                results.push(result);
            }
        }
        catch (error) {
            logger_1.logger.error(`Failed to crawl ${url}: ${error}`);
        }
    }
    return results;
}
function getCrawlerStats() {
    return {
        service: 'crawlee',
        version: '1.0.0',
        engine: 'playwright',
        timestamp: new Date().toISOString()
    };
}
//# sourceMappingURL=crawler.js.map