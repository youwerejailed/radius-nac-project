-- Test kullanıcıları
-- PAP için MD5 hash: 'sifre123' -> bunu API üzerinden hashleyeceğiz
-- Şimdilik cleartext-password ile başlıyoruz, sonra hashleyeceğiz

INSERT INTO radcheck (username, attribute, op, value) VALUES
('testuser',  'Cleartext-Password', ':=', 'sifre123'),
('adminuser', 'Cleartext-Password', ':=', 'admin123'),
('guestuser', 'Cleartext-Password', ':=', 'guest123');

-- MAC adresleri (MAB için)
INSERT INTO radcheck (username, attribute, op, value) VALUES
('aa:bb:cc:dd:ee:ff', 'Cleartext-Password', ':=', 'aa:bb:cc:dd:ee:ff');

-- Grup atamaları
INSERT INTO radusergroup (username, groupname, priority) VALUES
('testuser',  'employee', 1),
('adminuser', 'admin',    1),
('guestuser', 'guest',    1),
('aa:bb:cc:dd:ee:ff', 'employee', 1);

-- Grup VLAN cevapları
INSERT INTO radgroupreply (groupname, attribute, op, value) VALUES
('admin',    'Tunnel-Type',            ':=', '13'),
('admin',    'Tunnel-Medium-Type',     ':=', '6'),
('admin',    'Tunnel-Private-Group-Id',':=', '10'),
('employee', 'Tunnel-Type',            ':=', '13'),
('employee', 'Tunnel-Medium-Type',     ':=', '6'),
('employee', 'Tunnel-Private-Group-Id',':=', '20'),
('guest',    'Tunnel-Type',            ':=', '13'),
('guest',    'Tunnel-Medium-Type',     ':=', '6'),
('guest',    'Tunnel-Private-Group-Id',':=', '30');
