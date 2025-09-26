export interface CrawlResult {
    url: string;
    title: string;
    content: string;
    source: string;
    timestamp: Date;
}
export interface CrawlError {
    error: string;
}
export declare function crawlPage(url: string): Promise<CrawlResult | null>;
export declare function crawlMultiplePages(urls: string[]): Promise<CrawlResult[]>;
export declare function getCrawlerStats(): {
    service: string;
    version: string;
    engine: string;
    timestamp: string;
};
//# sourceMappingURL=crawler.d.ts.map