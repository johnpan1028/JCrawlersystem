export interface Page {
    id?: number;
    url: string;
    title: string;
    content: string;
    source: string;
    timestamp: Date;
    created_at?: Date;
}
export declare function initDB(): Promise<void>;
export declare function closeDB(): Promise<void>;
export declare function createTables(): Promise<void>;
export declare function savePage(pageData: Omit<Page, 'id' | 'created_at'>): Promise<boolean>;
export declare function getPageByUrl(url: string): Promise<Page | null>;
export declare function getPoolStatus(): {
    connected: boolean;
    totalCount?: number;
    idleCount?: number;
    waitingCount?: number;
};
//# sourceMappingURL=db.d.ts.map