INSERT INTO revisions(lane,epoch) VALUES (?,1) ON CONFLICT(lane) DO UPDATE SET epoch=epoch+1
