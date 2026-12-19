export const FESTIVAL_META = {
  name: 'TECHPULSE & CULTURE FEST 2026',
  edition: '14th Annual Edition',
  dates: 'Dec 19 – Dec 21, 2026',
  totalAttendees: 5000,
  initialBudget: 500000, // ₹5,00,000 (₹5 Lakh)
  totalVolunteers: 50,
  totalVenues: 10,
  totalEvents: 30,
};

export const INITIAL_VENUES = [
  { id: 'V1', name: 'Main Auditorium', type: 'Indoor', capacity: 1500, status: 'Open', floor: 'Block A', facilities: ['4K LED Wall', 'Dolby Audio', 'AC'] },
  { id: 'V2', name: 'Open Air Amphitheatre', type: 'Outdoor', capacity: 2000, status: 'Open', floor: 'Central Lawn', facilities: ['Concert Rig', 'Floodlights', 'Stage Truss'] },
  { id: 'V3', name: 'Innovation Lab 101', type: 'Indoor', capacity: 250, status: 'Open', floor: 'Tech Block', facilities: ['High-Speed WiFi', 'Projector', 'Power Strips'] },
  { id: 'V4', name: 'Seminar Hall B', type: 'Indoor', capacity: 350, status: 'Open', floor: 'Block B', facilities: ['Podium', 'PA System', 'AC'] },
  { id: 'V5', name: 'Robotics Arena', type: 'Indoor', capacity: 600, status: 'Open', floor: 'Mech Wing', facilities: ['Safety Mesh', '3-Phase Power', 'Scoreboard'] },
  { id: 'V6', name: 'Esports Bunker', type: 'Indoor', capacity: 400, status: 'Open', floor: 'CS Block', facilities: ['60 Gaming PCs', '1Gbps LAN', 'Caster Desk'] },
  { id: 'V7', name: 'Art & Design Studio', type: 'Indoor', capacity: 180, status: 'Open', floor: 'Fine Arts', facilities: ['Easels', 'Track Lighting', 'Sink'] },
  { id: 'V8', name: 'Quadrangle Stage', type: 'Outdoor', capacity: 900, status: 'Open', floor: 'East Quad', facilities: ['Portable PA', 'Canopy', 'Booths'] },
  { id: 'V9', name: 'Conference Room C', type: 'Indoor', capacity: 120, status: 'Open', floor: 'Admin Block', facilities: ['Video Conf', 'Whiteboard', 'AC'] },
  { id: 'V10', name: 'Sports Complex Court', type: 'Outdoor', capacity: 800, status: 'Open', floor: 'South Ground', facilities: ['Scoreboard', 'Floodlights', 'First Aid'] },
];

const eventTemplates = [
  ['Opening Keynote: AI & Society', 'Keynote', 'V1', 'Day 1 • 09:30 AM', 'Completed', 'Dr. Aarav Mehta', 28000, 1400, 5],
  ['Hackathon Kickoff: Build4Good', 'Tech', 'V3', 'Day 1 • 10:30 AM', 'Completed', 'Priya Nair', 35000, 240, 4],
  ['RoboWars: Heavyweight', 'Tech', 'V5', 'Day 1 • 11:30 AM', 'Ongoing', 'Vikram Sethi', 42000, 550, 5],
  ['Valorant Campus Cup', 'Gaming', 'V6', 'Day 1 • 12:00 PM', 'Ongoing', 'Rohan Kulkarni', 22000, 380, 3],
  ['Street Dance Showdown', 'Cultural', 'V2', 'Day 1 • 02:00 PM', 'Scheduled', 'Crew Xperience', 30000, 1800, 6],
  ['UI/UX Design Sprint', 'Workshop', 'V7', 'Day 1 • 02:30 PM', 'Scheduled', 'Ananya Rao', 12000, 150, 2],
  ['Startup Pitch Arena', 'Keynote', 'V4', 'Day 1 • 03:30 PM', 'Scheduled', 'Karan Johar (VC)', 18000, 320, 3],
  ['Acoustic Sunset Jam', 'Cultural', 'V8', 'Day 1 • 05:00 PM', 'Scheduled', 'The Indie Collective', 15000, 750, 3],
  ['EDM Night: Neon Pulse', 'Cultural', 'V2', 'Day 1 • 07:30 PM', 'Scheduled', 'DJ Zephyr', 65000, 2000, 6],
  ['Midnight CTF Cybersecurity', 'Tech', 'V6', 'Day 1 • 10:00 PM', 'Scheduled', 'NullSec Club', 14000, 300, 2],

  ['GenAI Agents Workshop', 'Workshop', 'V3', 'Day 2 • 09:30 AM', 'Scheduled', 'Siddharth Verma', 16000, 230, 2],
  ['3x3 Basketball Blitz', 'Sports', 'V10', 'Day 2 • 10:00 AM', 'Scheduled', 'Coach D. Singh', 19000, 650, 4],
  ['Battle of the Bands', 'Cultural', 'V2', 'Day 2 • 12:00 PM', 'Scheduled', '5 Campus Bands', 38000, 1900, 5],
  ['Product Teardown Live', 'Workshop', 'V4', 'Day 2 • 01:30 PM', 'Scheduled', 'Meera Krishnan', 11000, 280, 2],
  ['Drone Racing League', 'Tech', 'V5', 'Day 2 • 02:30 PM', 'Scheduled', 'AeroClub', 29000, 500, 4],
  ['Digital Illustration Jam', 'Cultural', 'V7', 'Day 2 • 03:00 PM', 'Scheduled', 'Kabir Das', 9000, 140, 2],
  ['Fireside: Future of FinTech', 'Keynote', 'V1', 'Day 2 • 04:00 PM', 'Scheduled', 'Neha Gupta', 24000, 1100, 3],
  ['Stand-up Comedy Night', 'Cultural', 'V1', 'Day 2 • 06:30 PM', 'Scheduled', 'Aakash & Friends', 45000, 1450, 4],
  ['FIFA 26 Knockout', 'Gaming', 'V6', 'Day 2 • 07:00 PM', 'Scheduled', 'Gaming Guild', 12000, 350, 2],
  ['Night Market & Food Fest', 'Cultural', 'V8', 'Day 2 • 08:00 PM', 'Scheduled', 'Student Council', 20000, 880, 4],

  ['Cloud Native Bootcamp', 'Workshop', 'V3', 'Day 3 • 09:30 AM', 'Scheduled', 'DevOps Guild', 13000, 220, 2],
  ['Debate Finals: AI Ethics', 'Keynote', 'V9', 'Day 3 • 10:30 AM', 'Scheduled', 'LitSoc', 8000, 110, 2],
  ['Futsal Championship', 'Sports', 'V10', 'Day 3 • 11:00 AM', 'Scheduled', 'Sports Comm', 21000, 720, 4],
  ['Cosplay & Fashion Walk', 'Cultural', 'V8', 'Day 3 • 01:00 PM', 'Scheduled', 'Vogue Club', 26000, 850, 4],
  ['Hackathon Demo Day', 'Tech', 'V1', 'Day 3 • 02:30 PM', 'Scheduled', 'Jury Panel', 15000, 1200, 3],
  ['Pottery & Zine Making', 'Workshop', 'V7', 'Day 3 • 03:00 PM', 'Scheduled', 'ArtSoc', 8500, 120, 2],
  ['Alumni Founders Panel', 'Keynote', 'V4', 'Day 3 • 04:00 PM', 'Scheduled', 'Alumni Assoc', 12000, 300, 2],
  ['Classical Fusion Night', 'Cultural', 'V1', 'Day 3 • 05:30 PM', 'Scheduled', 'Raaga Ensemble', 28000, 1300, 3],
  ['Closing Ceremony & Awards', 'Keynote', 'V2', 'Day 3 • 07:00 PM', 'Scheduled', 'Dean & Sponsors', 32000, 2000, 5],
  ['Grand Finale Concert', 'Cultural', 'V2', 'Day 3 • 08:30 PM', 'Scheduled', 'The Local Train', 85000, 2000, 6],
];

export const INITIAL_EVENTS = eventTemplates.map((item, idx) => ({
  id: `E${String(idx + 1).padStart(2, '0')}`,
  name: item[0],
  category: item[1],
  venueId: item[2],
  timeSlot: item[3],
  status: item[4],
  speaker: item[5],
  budget: item[6],
  expectedAttendees: item[7],
  volunteersCount: item[8],
}));

const roles = ['Stage Ops', 'Crowd Control', 'Tech Support', 'Hospitality', 'Security', 'Medical'];
const firstNames = ['Aarav', 'Diya', 'Kabir', 'Sneha', 'Rohan', 'Ananya', 'Vikram', 'Ishita', 'Arjun', 'Meera'];
const lastNames = ['Sharma', 'Patel', 'Nair', 'Verma', 'Kulkarni', 'Reddy', 'Gupta', 'Joshi', 'Singh', 'Rao'];

export const INITIAL_VOLUNTEERS = Array.from({ length: 50 }, (_, i) => {
  const eventIndex = i % 30;
  const role = roles[i % roles.length];
  const status = i < 36 ? 'Active' : i < 45 ? 'Standby' : 'Break';
  return {
    id: `VOL-${String(i + 1).padStart(2, '0')}`,
    name: `${firstNames[i % firstNames.length]} ${lastNames[(i * 3) % lastNames.length]}`,
    role,
    assignedEventId: `E${String(eventIndex + 1).padStart(2, '0')}`,
    shift: i % 2 === 0 ? 'Morning (08:00 - 16:00)' : 'Evening (14:00 - 22:00)',
    status,
    phone: `+91 98${String(10000000 + i * 13791).slice(0, 8)}`,
  };
});

export const INITIAL_BUDGET_ITEMS = [
  { id: 'B1', category: 'Stage & Sound Production', allocated: 145000, spent: 112000, status: 'On Track' },
  { id: 'B2', category: 'Artist & Speaker Honorarium', allocated: 130000, spent: 95000, status: 'On Track' },
  { id: 'B3', category: 'Prizes & Hackathon Grants', allocated: 85000, spent: 60000, status: 'On Track' },
  { id: 'B4', category: 'Logistics, Security & Medical', allocated: 65000, spent: 48000, status: 'On Track' },
  { id: 'B5', category: 'Marketing, Merch & Passes', allocated: 45000, spent: 39000, status: 'Near Limit' },
  { id: 'B6', category: 'Emergency Crisis Reserve', allocated: 30000, spent: 5000, status: 'Protected' },
];

export const INITIAL_SPONSORS = [
  { id: 'S1', name: 'ByteCraft Cloud', tier: 'Title Sponsor', contribution: 150000, status: 'Confirmed' },
  { id: 'S2', name: 'VoltEnergy Drinks', tier: 'Co-Sponsor', contribution: 75000, status: 'Confirmed' },
  { id: 'S3', name: 'FinEdge Capital', tier: 'Track Sponsor', contribution: 50000, status: 'Confirmed' },
];

export const INITIAL_LOGS = [
  {
    id: 'LOG-101',
    timestamp: '19 Dec • 09:30 AM',
    type: 'System',
    actor: 'Deterministic Scheduler',
    title: 'Initial Festival Schedule Locked',
    description: 'Assigned 30 events across 10 venues and 50 volunteers within ₹5,00,000 budget.',
    impact: '0 conflicts',
  },
  {
    id: 'LOG-102',
    timestamp: '19 Dec • 10:45 AM',
    type: 'Completed',
    actor: 'Ops Monitor',
    title: 'E01 Opening Keynote Marked Completed',
    description: 'Dr. Aarav Mehta concluded keynote at Main Auditorium (1,400 attendees). Locked from future rescheduling.',
    impact: 'Immutable',
  },
  {
    id: 'LOG-103',
    timestamp: '19 Dec • 11:40 AM',
    type: 'Completed',
    actor: 'Ops Monitor',
    title: 'E02 Hackathon Kickoff Marked Completed',
    description: '240 hackers checked into Innovation Lab 101. Volunteers reassigned to RoboWars.',
    impact: 'Immutable',
  },
];

export const PRESET_CRISES = [
  {
    label: 'Venue Closure (Rain)',
    prompt: 'Heavy rain alert! Close Open Air Amphitheatre (V2) for Day 1 evening and move EDM Night: Neon Pulse to Main Auditorium or reschedule.',
  },
  {
    label: 'Speaker Cancellation',
    prompt: 'DJ Zephyr cancelled last minute due to flight delay. Find a backup or reschedule EDM Night: Neon Pulse without exceeding budget.',
  },
  {
    label: 'Sponsor Withdrawal',
    prompt: 'VoltEnergy Drinks withdrew their ₹75,000 sponsorship. Rebalance non-essential event budgets while keeping completed events untouched.',
  },
];

export const STUDENT_NOTIFICATIONS = [
  {
    id: 'N1',
    type: 'Rescheduled',
    eventId: 'E09',
    title: 'EDM Night: Neon Pulse — Venue & Artist Update',
    message: 'Moved from Open Air Amphitheatre (V2) to Main Auditorium (V1) due to weather advisory. Backup headliner DJ Nova confirmed.',
    timestamp: '15 mins ago',
    unread: true,
  },
  {
    id: 'N2',
    type: 'Info',
    eventId: 'E03',
    title: 'RoboWars: Heavyweight — Doors Open',
    message: 'Check-in is now open at Robotics Arena (V5). Please carry your student ID card.',
    timestamp: '1 hour ago',
    unread: true,
  },
  {
    id: 'N3',
    type: 'Cancelled',
    eventId: 'E16',
    title: 'Digital Illustration Jam — Time Slot Notice',
    message: 'Please note: Seating is limited to 140 participants on a first-come, first-served basis.',
    timestamp: '3 hours ago',
    unread: false,
  },
];

export function getEventDescription(ev) {
  return `Join ${ev.speaker} for "${ev.name}", a flagship ${ev.category.toLowerCase()} session at TechPulse & Culture Fest 2026. Expect hands-on insights, live Q&A, and high-energy campus participation.`;
}
