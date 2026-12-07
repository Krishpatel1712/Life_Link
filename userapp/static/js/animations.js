document.addEventListener("DOMContentLoaded", () => {
    // -------------------------------------------------------------
    // 1. Entrance & Hero Animations on Page Load
    // -------------------------------------------------------------
    setTimeout(() => {
        const heroes = document.querySelectorAll('.hero-wrapper');
        heroes.forEach(hero => hero.classList.add('hero-active'));
        
        const staggerRows = document.querySelectorAll('.stagger-row');
        staggerRows.forEach(row => row.classList.add('stagger-active'));
    }, 100);

    // 2. Automatic Card Flipping (Back to Front) after page load
    setTimeout(() => {
        const flipCards = document.querySelectorAll('.flip-card-container');
        flipCards.forEach((card, index) => {
            // Slight stagger delay for multiple flip cards
            setTimeout(() => {
                card.classList.add('flipped');
            }, index * 200);
        });
    }, 800);


    // -------------------------------------------------------------
    // 3. Scroll Reveal (Bottom-to-Up reveal for other sections)
    // -------------------------------------------------------------
    const revealCallback = (entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                // Unobserve after revealing to prevent repeated triggering
                observer.unobserve(entry.target);
            }
        });
    };

    const revealObserver = new IntersectionObserver(revealCallback, {
        root: null, // viewport
        threshold: 0.1, // trigger when 10% of element is visible
        rootMargin: "0px 0px -50px 0px" // trigger slightly before entering fully
    });

    const revealElements = document.querySelectorAll('.scroll-reveal, .reveal-left-zoom, .reveal-right-zoom');
    revealElements.forEach(el => revealObserver.observe(el));


    // -------------------------------------------------------------
    // 4. Homepage Hero Background Slideshow (Handled by Bootstrap)
    // -------------------------------------------------------------

    // -------------------------------------------------------------
    // 5. Interactive Eligibility Quiz Widget
    // -------------------------------------------------------------
    const quizCard = document.querySelector('.quiz-wrapper');
    if (quizCard) {
        const quizSlides = quizCard.querySelectorAll('.quiz-slide');
        let currentStep = 0;
        let answers = {};

        window.selectQuizOption = (step, value) => {
            answers[step] = value;
            quizSlides[currentStep].classList.remove('active');
            
            if (value === 'no' && (step === 1 || step === 2)) {
                // If answer is "No" to age check or condition check -> fail state
                quizCard.querySelector('#quiz-slide-fail').classList.add('active');
                currentStep = -1; // failed state flag
            } else {
                currentStep++;
                if (currentStep < quizSlides.length) {
                    quizSlides[currentStep].classList.add('active');
                }
            }
        };

        window.resetQuiz = () => {
            quizSlides.forEach(s => s.classList.remove('active'));
            currentStep = 0;
            answers = {};
            quizSlides[0].classList.add('active');
        };
    }

    // -------------------------------------------------------------
    // 6. Live Matching Activity Ticker Simulation
    // -------------------------------------------------------------
    const tickerItems = [
        { info: "Vadodara General Hospital registered a Kidney (A+)", time: "Just now", status: "Matching", badge: "status-matching" },
        { info: "Heart matched & successfully routed to Apollo Surat", time: "2 hours ago", status: "Completed", badge: "status-completed" },
        { info: "Cornea matched at Ahmedabad Civil Hospital", time: "5 hours ago", status: "In Transit", badge: "status-transit" },
        { info: "Kidney (O-) pledged by donor at Vadodara Trust", time: "7 hours ago", status: "Completed", badge: "status-completed" },
        { info: "Liver transplant transport successfully tracked", time: "1 day ago", status: "Completed", badge: "status-completed" }
    ];

    const tickerList = document.getElementById('live-matching-ticker');
    if (tickerList) {
        // Function to update the times and status badges dynamically
        setInterval(() => {
            const statuses = ["Matching", "In Transit", "Completed"];
            const badges = ["status-matching", "status-transit", "status-completed"];
            const idx = Math.floor(Math.random() * statuses.length);
            
            const firstBadge = tickerList.querySelector('.ticker-item:first-child .status-badge');
            if (firstBadge) {
                firstBadge.className = 'status-badge ' + badges[idx];
                firstBadge.innerHTML = `<span class="pulse-dot"></span> ${statuses[idx]}`;
            }
        }, 6000);
    }
});
