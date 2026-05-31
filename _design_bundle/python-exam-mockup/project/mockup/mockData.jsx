// Mock exam data mirroring the real exam JSON shape from generator.py

const MOCK_EXAM = {
  mcq: [
    {
      subject: "Control Flow",
      question: "What does the following code output?",
      code_snippet: "i = 10\nwhile(i > 0):\n    if i == 7:\n        i -= 1\n        continue\n    print(i, end=' ')\n    i -= 1",
      options: {
        A: "10 9 8 7 6 5 4 3 2 1",
        B: "10 9 8 6 5 4 3 2 1",
        C: "10 9 8 7 5 4 3 2 1",
        D: "Infinite loop",
      },
      correct: "B",
    },
    {
      subject: "Data Structures",
      question: "What does the 'immutable' property of tuples mean in Python?",
      code_snippet: "",
      options: {
        A: "The tuple's contents cannot change once created",
        B: "Tuples cannot contain mutable objects",
        C: "Tuples must be defined with constants only",
        D: "Tuples are stored in read-only memory",
      },
      correct: "A",
    },
    {
      subject: "NumPy",
      question: "What does the following code output?",
      code_snippet: "import numpy as np\na = np.array([[1,2,3],[4,5,6]])\nprint(a.shape)",
      options: { A: "(3, 2)", B: "(2, 3)", C: "(6,)", D: "2" },
      correct: "B",
    },
    {
      subject: "Pandas",
      question: "Which pandas method is used to select rows by label?",
      code_snippet: "",
      options: { A: "df.iloc[]", B: "df.select()", C: "df.loc[]", D: "df.at[]" },
      correct: "C",
    },
    {
      subject: "Functions",
      question: "What error does the following code raise?",
      code_snippet: "def greet(name, msg='Hi'):\n    return f'{msg}, {name}!'\n\nprint(greet(msg='Hello'))",
      options: {
        A: "SyntaxError",
        B: "TypeError: missing 1 required positional argument",
        C: "NameError",
        D: "Nothing — prints 'Hello, !'",
      },
      correct: "B",
    },
    {
      subject: "Best Practices",
      question: "Which approach is preferred for checking if a variable is None?",
      code_snippet: "",
      options: { A: "x == None", B: "x is None", C: "not x", D: "bool(x) == False" },
      correct: "B",
    },
    {
      subject: "Data Structures",
      question: "What is the main difference between append() and extend() on a list?",
      code_snippet: "",
      options: {
        A: "append adds one element; extend adds items from an iterable",
        B: "append is faster than extend",
        C: "extend only works with strings",
        D: "There is no difference",
      },
      correct: "A",
    },
    {
      subject: "Matplotlib",
      question: "Which matplotlib function is used to create scatter plots?",
      code_snippet: "",
      options: { A: "plt.plot()", B: "plt.bar()", C: "plt.scatter()", D: "plt.dots()" },
      correct: "C",
    },
    // placeholders for nav (we'll show answered/unanswered)
    ...Array.from({ length: 12 }, (_, i) => ({
      subject: ["Control Flow","Data Structures","NumPy","Pandas","Functions","Matplotlib"][i % 6],
      question: `Placeholder question ${i + 9} — mocked for navigation demo.`,
      code_snippet: i % 3 === 0 ? "x = [1, 2, 3]\nprint(x[::-1])" : "",
      options: { A: "Option A", B: "Option B", C: "Option C", D: "Option D" },
      correct: "A",
    })),
  ],
  code: [
    {
      subject: "Control Flow",
      prompt: "Write code that produces the following output:",
      expected_output: "0\n2\n4\n6\n8",
      solution_code: "for i in range(0, 10, 2):\n    print(i)",
    },
    {
      subject: "Data Structures",
      prompt: "Write code that produces the following output:",
      expected_output: "{'a': 1, 'b': 4, 'c': 9}",
      solution_code: "print({c: (i+1)**2 for i, c in enumerate('abc')})",
    },
    {
      subject: "Pandas",
      prompt: "Write code that produces the following output:",
      expected_output: "   A  B\n0  1  4\n1  2  5",
      solution_code: "",
    },
    {
      subject: "NumPy",
      prompt: "Write code that produces the following output:",
      expected_output: "[2 4 6 8]",
      solution_code: "",
    },
    {
      subject: "Functions",
      prompt: "Write code that produces the following output:",
      expected_output: "15",
      solution_code: "",
    },
    {
      subject: "Functions",
      prompt: "Write code that produces the following output:",
      expected_output: "Hello, Alice! You are 30 years old.",
      solution_code: "",
    },
  ],
};

// Subject color map (all share chroma/lightness, only hue varies — per design guidance)
const SUBJECT_COLORS = {
  "Control Flow":    "oklch(0.75 0.14 290)",  // violet
  "Data Structures": "oklch(0.75 0.14 210)",  // cyan
  "NumPy":           "oklch(0.75 0.14 160)",  // teal-green
  "Pandas":          "oklch(0.75 0.14 60)",   // amber
  "Matplotlib":      "oklch(0.75 0.14 20)",   // coral
  "Functions":       "oklch(0.75 0.14 330)",  // pink
  "Best Practices":  "oklch(0.75 0.14 110)",  // lime
};

// Mock results for the results screen
const MOCK_RESULTS = {
  score: 82,
  mcq_results: [
    { correct: true,  correct_answer: "B", explanation: "" },
    { correct: true,  correct_answer: "A", explanation: "" },
    { correct: false, correct_answer: "B", explanation: "The shape is (rows, cols) = (2, 3). You selected (3, 2)." },
    { correct: true,  correct_answer: "C", explanation: "" },
    { correct: true,  correct_answer: "B", explanation: "" },
    { correct: true,  correct_answer: "B", explanation: "" },
    { correct: true,  correct_answer: "A", explanation: "" },
    { correct: false, correct_answer: "C", explanation: "plt.scatter() is the correct function." },
    ...Array.from({ length: 12 }, (_, i) => ({
      correct: i % 3 !== 0,
      correct_answer: "A",
      explanation: i % 3 === 0 ? "See the lecture on this topic." : "",
    })),
  ],
  code_results: [
    { score: 10, actual_output: "0\n2\n4\n6\n8", explanation: "Perfect — clean use of range with step." },
    { score: 10, actual_output: "{'a': 1, 'b': 4, 'c': 9}", explanation: "Good dict comprehension." },
    { score: 6, actual_output: "   A  B\n0  1  4", explanation: "Missing second row. Check your DataFrame construction." },
    { score: 10, actual_output: "[2 4 6 8]", explanation: "Correct." },
    { score: 8, actual_output: "15", explanation: "Output matches but the solution could be more concise." },
    { score: 0, actual_output: "(no answer)", explanation: "No code submitted." },
  ],
};

// History entries from question_history.json
const MOCK_HISTORY = [
  { date: "Apr 18", time: "22:49", score: 68, total_questions: 26, mastered: 18 },
  { date: "Apr 19", time: "10:32", score: 82, total_questions: 26, mastered: 23 },
  { date: "Apr 19", time: "13:08", score: 88, total_questions: 26, mastered: 23 },
];

// Mastery per subject (derived, mock)
const SUBJECT_MASTERY = [
  { subject: "Control Flow",    seen: 14, mastered: 12 },
  { subject: "Data Structures", seen: 18, mastered: 14 },
  { subject: "NumPy",           seen: 11, mastered: 8 },
  { subject: "Pandas",          seen: 22, mastered: 15 },
  { subject: "Matplotlib",      seen: 7,  mastered: 4 },
  { subject: "Functions",       seen: 13, mastered: 11 },
  { subject: "Best Practices",  seen: 5,  mastered: 4 },
];

Object.assign(window, { MOCK_EXAM, MOCK_RESULTS, MOCK_HISTORY, SUBJECT_COLORS, SUBJECT_MASTERY });
