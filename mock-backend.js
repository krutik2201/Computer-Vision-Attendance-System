const http = require('http');

const PORT = 8000;

const server = http.createServer((req, res) => {
    // Add CORS headers so frontend accepts the response
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, PATCH, DELETE');
    res.setHeader('Access-Control-Allow-Headers', '*');
    res.setHeader('Content-Type', 'application/json');

    // Handle preflight OPTIONS request
    if (req.method === 'OPTIONS') {
        res.writeHead(200);
        res.end();
        return;
    }

    console.log(`[MOCK BACKEND] Received ${req.method} ${req.url}`);

    // Return mock data based on the route
    // Generate a valid mock JWT
    const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64').replace(/=/g, '');
    const payload = Buffer.from(JSON.stringify({ 
        sub: '123', 
        role: 'admin', 
        exp: Math.floor(Date.now() / 1000) + (60 * 60 * 24) // 24 hours 
    })).toString('base64').replace(/=/g, '');
    const signature = 'mock_signature_does_not_matter';
    const fakeJwt = `${header}.${payload}.${signature}`;

    let responseData = { success: true, message: "Mock response" };

    if (req.url.includes('/auth/login')) {
        responseData = {
            access_token: fakeJwt,
            refresh_token: fakeJwt,
            token_type: "bearer"
        };
    } else if (req.url.includes('/users/me')) {
        responseData = {
            id: "123",
            email: "admin@admin.com",
            full_name: "Mock Admin",
            role: { name: "admin" }, // Note: frontend expects user.role.name
            department: { name: "CS" },
            is_active: true
        };
    } else if (req.url.includes('/analytics/dashboard')) {
        responseData = {
            present_today: 15,
            absent_today: 5,
            late_today: 2,
            total_users: 22,
            recognition_accuracy: 98.5
        };
    } else if (req.url.includes('/analytics/daily')) {
        responseData = [];
    } else if (req.url.includes('/attendance')) {
        responseData = { items: [], total: 0, page: 1, size: 5, pages: 0 };
    } else if (req.url.includes('/cameras')) {
        responseData = [];
    }

    res.writeHead(200);
    res.end(JSON.stringify(responseData));
});

server.listen(PORT, () => {
    console.log(`[MOCK BACKEND] Server running on http://localhost:${PORT}`);
    console.log(`This is a temporary Node.js mock backend to prevent 502 errors!`);
});
