"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const express_1 = __importDefault(require("express"));
const cors_1 = __importDefault(require("cors"));
const db_1 = require("./db");
const crawler_1 = require("./crawler");
const logger_1 = require("./logger");
const app = (0, express_1.default)();
app.use((0, cors_1.default)());
app.use(express_1.default.json());
app.use(express_1.default.urlencoded({ extended: true }));
app.use((req, res, next) => {
    logger_1.logger.info(`${req.method} ${req.path} - ${req.ip}`);
    next();
});
app.post('/crawl', async (req, res) => {
    try {
        const { url } = req.body;
        if (!url) {
            res.status(400).json({
                error: 'URL is required'
            });
            return;
        }
        if (!url.startsWith('http://') && !url.startsWith('https://')) {
            res.status(400).json({
                error: 'URL must start with http:// or https://'
            });
            return;
        }
        logger_1.logger.info(`Received crawl request for: ${url}`);
        const result = await (0, crawler_1.crawlPage)(url);
        if (!result) {
            res.status(500).json({
                error: 'Failed to crawl page: no content found'
            });
            return;
        }
        res.json(result);
    }
    catch (error) {
        logger_1.logger.error(`Crawl error: ${error}`);
        res.status(500).json({
            error: `Failed to crawl page: ${error instanceof Error ? error.message : String(error)}`
        });
    }
});
app.get('/health', (req, res) => {
    res.json({
        status: 'ok'
    });
});
app.get('/', (req, res) => {
    res.json({
        service: 'Crawlee Web Crawler Service',
        version: '1.0.0',
        description: 'A web crawler microservice based on Crawlee and Express',
        endpoints: {
            'POST /crawl': 'Crawl a web page',
            'GET /health': 'Health check',
            'GET /': 'Service information'
        },
        timestamp: new Date().toISOString()
    });
});
app.use('*', (req, res) => {
    res.status(404).json({
        error: `Route ${req.method} ${req.originalUrl} not found`
    });
});
app.use((error, req, res, next) => {
    logger_1.logger.error(`Unhandled error: ${error.message}`);
    res.status(500).json({
        error: 'Internal server error'
    });
});
const PORT = process.env.PORT || 8003;
async function startServer() {
    try {
        logger_1.logger.info('Initializing database...');
        await (0, db_1.initDB)();
        await (0, db_1.createTables)();
        logger_1.logger.info('Database initialized successfully');
        const server = app.listen(PORT, () => {
            logger_1.logger.info(`Crawlee service started on port ${PORT}`);
            logger_1.logger.info(`Health check: http://localhost:${PORT}/health`);
            logger_1.logger.info(`Crawl endpoint: http://localhost:${PORT}/crawl`);
        });
        const gracefulShutdown = async (signal) => {
            logger_1.logger.info(`Received ${signal}, shutting down gracefully...`);
            server.close(async () => {
                logger_1.logger.info('HTTP server closed');
                try {
                    await (0, db_1.closeDB)();
                    logger_1.logger.info('Database connection closed');
                }
                catch (error) {
                    logger_1.logger.error(`Error closing database: ${error}`);
                }
                process.exit(0);
            });
            setTimeout(() => {
                logger_1.logger.error('Forced shutdown due to timeout');
                process.exit(1);
            }, 10000);
        };
        process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
        process.on('SIGINT', () => gracefulShutdown('SIGINT'));
    }
    catch (error) {
        logger_1.logger.error(`Failed to start server: ${error}`);
        process.exit(1);
    }
}
if (require.main === module) {
    startServer();
}
exports.default = app;
//# sourceMappingURL=index.js.map