"""
Training Data Generator for Question Generation Fine-tuning

Generates JSONL dataset for fine-tuning T5 on HR interview question generation.
Expanded to generate 10-15k diverse training examples.
"""
import json
import random
from pathlib import Path
from typing import List, Dict
import itertools

# Expanded Skills taxonomy for generating diverse training examples
SKILLS_BY_DOMAIN = {
    "programming": [
        "Python", "JavaScript", "Java", "C++", "Go", "Rust", "TypeScript", "Ruby", "PHP", "Kotlin",
        "Swift", "Scala", "C#", "Perl", "R", "MATLAB", "Objective-C", "Dart", "Lua", "Haskell",
        "Clojure", "Elixir", "F#", "Julia", "Groovy", "Shell Scripting", "PowerShell", "VBA"
    ],
    "frontend": [
        "React", "Angular", "Vue.js", "Next.js", "HTML/CSS", "Tailwind CSS", "Redux", "Svelte",
        "jQuery", "Bootstrap", "Material UI", "Webpack", "Babel", "SASS/SCSS", "TypeScript",
        "Gatsby", "Nuxt.js", "Styled Components", "Storybook", "Figma", "Adobe XD", "Responsive Design"
    ],
    "backend": [
        "Django", "FastAPI", "Flask", "Express", "Spring Boot", "Node.js", "Rails", "ASP.NET",
        "NestJS", "Koa", "Gin", "Echo", "Laravel", "Symfony", "Phoenix", "Actix", "Rocket",
        "gRPC", "GraphQL", "REST API Design", "Microservices", "Serverless", "WebSockets"
    ],
    "database": [
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra", "DynamoDB",
        "Oracle", "SQL Server", "SQLite", "Neo4j", "CouchDB", "InfluxDB", "TimescaleDB",
        "MariaDB", "Firebase", "Supabase", "Prisma", "Sequelize", "TypeORM", "Database Design"
    ],
    "cloud": [
        "AWS", "Azure", "Google Cloud", "Docker", "Kubernetes", "Terraform", "Jenkins",
        "CloudFormation", "Pulumi", "Ansible", "Chef", "Puppet", "Vagrant", "Helm",
        "AWS Lambda", "Azure Functions", "Cloud Run", "ECS", "EKS", "AKS", "GKE",
        "S3", "EC2", "RDS", "CloudFront", "API Gateway", "IAM", "VPC", "Load Balancing"
    ],
    "data": [
        "Machine Learning", "Data Science", "TensorFlow", "PyTorch", "Pandas", "SQL", "Apache Spark",
        "Scikit-learn", "Keras", "NumPy", "Data Visualization", "Tableau", "Power BI", "Looker",
        "ETL", "Data Warehousing", "Snowflake", "Databricks", "Airflow", "dbt", "Kafka",
        "Hadoop", "Hive", "Presto", "Data Modeling", "Statistics", "A/B Testing", "Feature Engineering"
    ],
    "devops": [
        "CI/CD", "Git", "Linux", "Ansible", "Prometheus", "Grafana", "Nginx",
        "GitHub Actions", "GitLab CI", "CircleCI", "Travis CI", "ArgoCD", "Spinnaker",
        "Datadog", "New Relic", "Splunk", "ELK Stack", "Jaeger", "OpenTelemetry",
        "SRE", "Infrastructure as Code", "Configuration Management", "Monitoring", "Alerting"
    ],
    "security": [
        "Security Best Practices", "OAuth", "JWT", "OWASP", "Penetration Testing", "Security Audits",
        "Encryption", "SSL/TLS", "Identity Management", "RBAC", "Zero Trust", "SOC2", "GDPR",
        "Vulnerability Assessment", "Security Monitoring", "Incident Response", "Compliance"
    ],
    "mobile": [
        "iOS Development", "Android Development", "React Native", "Flutter", "Xamarin",
        "Swift", "Kotlin", "Objective-C", "Mobile UI/UX", "App Store Optimization",
        "Push Notifications", "Mobile Security", "Offline Storage", "Mobile Testing"
    ],
    "testing": [
        "Unit Testing", "Integration Testing", "E2E Testing", "TDD", "BDD", "Jest", "Pytest",
        "Selenium", "Cypress", "Playwright", "JUnit", "Mocha", "Chai", "TestNG",
        "Load Testing", "Performance Testing", "Security Testing", "API Testing", "Postman"
    ],
    "architecture": [
        "System Design", "Microservices Architecture", "Event-Driven Architecture", "Domain-Driven Design",
        "CQRS", "Event Sourcing", "API Design", "Scalability", "High Availability", "Fault Tolerance",
        "Distributed Systems", "Message Queues", "Caching Strategies", "Database Sharding"
    ],
    "ai_ml": [
        "Deep Learning", "Natural Language Processing", "Computer Vision", "Reinforcement Learning",
        "LLMs", "Transformers", "BERT", "GPT", "Generative AI", "MLOps", "Model Deployment",
        "Feature Store", "Model Monitoring", "AutoML", "Neural Networks", "CNNs", "RNNs", "GANs"
    ]
}

# Expanded job titles
JOB_TITLES = [
    "Software Engineer", "Senior Software Engineer", "Staff Software Engineer", "Principal Engineer",
    "Full Stack Developer", "Backend Developer", "Frontend Developer", "Data Scientist",
    "Machine Learning Engineer", "DevOps Engineer", "Cloud Architect", "Solutions Architect",
    "Technical Lead", "Engineering Manager", "Product Engineer", "Platform Engineer",
    "Site Reliability Engineer", "Security Engineer", "QA Engineer", "Test Automation Engineer",
    "Mobile Developer", "iOS Developer", "Android Developer", "Data Engineer", "Analytics Engineer",
    "AI/ML Engineer", "Research Engineer", "Infrastructure Engineer", "Systems Engineer",
    "API Developer", "Integration Engineer", "Database Administrator", "Technical Program Manager"
]

# Experience levels
EXPERIENCE_LEVELS = ["entry-level", "junior", "mid-level", "senior", "lead", "principal", "staff"]

# Interview stages
INTERVIEW_STAGES = ["initial screening", "technical phone screen", "onsite interview", "final round", "system design round"]

# Greatly expanded question templates
TECHNICAL_QUESTION_TEMPLATES = [
    {
        "input": "Generate a technical interview question for a {job_title} candidate with {skill} experience.",
        "outputs": [
            "Can you describe your experience with {skill}? What types of projects have you built using it?",
            "What do you consider best practices when working with {skill}?",
            "Describe a challenging problem you solved using {skill}. What was your approach?",
            "How do you stay updated with the latest developments in {skill}?",
            "What are the pros and cons of {skill} compared to alternatives you've used?",
            "Can you walk me through how you would architect a solution using {skill}?",
            "What testing strategies do you use when working with {skill}?",
            "Describe a time when you had to debug a complex issue in {skill}. How did you approach it?",
            "How would you explain the core concepts of {skill} to a non-technical stakeholder?",
            "What's the biggest mistake you've made while working with {skill} and how did you fix it?",
            "Describe how you would optimize performance when using {skill} in a production environment.",
            "What security considerations do you keep in mind when working with {skill}?",
            "How do you handle error handling and logging when working with {skill}?",
            "What's your approach to documentation when building systems with {skill}?",
            "How would you mentor a junior developer learning {skill}?",
        ]
    },
    {
        "input": "Create an interview question to assess {skill} proficiency for {job_title} role.",
        "outputs": [
            "How would you explain {skill} to someone new to the technology?",
            "What's the most complex feature you've implemented using {skill}?",
            "How do you handle performance optimization in {skill}?",
            "What design patterns do you commonly use with {skill}?",
            "How do you ensure code quality when working with {skill}?",
            "Describe your workflow when starting a new project with {skill}.",
            "What monitoring and observability tools do you use with {skill}?",
            "How do you approach scaling applications built with {skill}?",
            "What's your strategy for managing technical debt in {skill} projects?",
            "How do you handle versioning and backward compatibility with {skill}?",
            "Describe your approach to continuous integration when working with {skill}.",
            "What are the key metrics you track when running {skill} in production?",
        ]
    },
    {
        "input": "Generate a question about {skill} for HR screening of {job_title} candidates.",
        "outputs": [
            "Tell me about your background with {skill}. How did you get started?",
            "What level of proficiency would you rate yourself in {skill}?",
            "How long have you been working with {skill}?",
            "What certifications or training have you completed for {skill}?",
            "Can you give an example of how you used {skill} in your previous role?",
            "What aspects of {skill} do you find most interesting?",
            "What resources do you use to improve your {skill} knowledge?",
            "Have you contributed to any open source projects involving {skill}?",
            "What's your favorite feature or capability of {skill}?",
        ]
    },
    {
        "input": "Create a {experience_level} interview question about {skill} for {job_title}.",
        "outputs": [
            "Walk me through a recent project where you used {skill}. What was your specific contribution?",
            "How would you compare {skill} with similar technologies you've worked with?",
            "What challenges have you faced while learning {skill} and how did you overcome them?",
            "Describe the architecture of a system you built using {skill}.",
            "How do you approach troubleshooting issues in {skill} applications?",
            "What would you change about {skill} if you could?",
            "How do you keep your {skill} skills sharp and up-to-date?",
        ]
    },
    {
        "input": "Generate a coding question about {skill} for a {job_title} interview.",
        "outputs": [
            "Write a function using {skill} that demonstrates proper error handling.",
            "Implement a simple caching mechanism using {skill} concepts.",
            "Create a basic REST API endpoint using {skill} best practices.",
            "Write code to parse and transform data using {skill}.",
            "Implement a retry mechanism with exponential backoff using {skill}.",
            "Create a simple unit test for a common use case in {skill}.",
        ]
    },
    {
        "input": "What {skill} question should I ask a {job_title} in the {interview_stage}?",
        "outputs": [
            "Can you describe your most significant contribution to a project using {skill}?",
            "What would be your approach to implementing a new feature using {skill}?",
            "How do you handle edge cases and error scenarios in {skill} applications?",
            "Describe your experience with {skill} in a team environment.",
            "What tools do you use alongside {skill} to improve your productivity?",
        ]
    },
]

SCENARIO_QUESTION_TEMPLATES = [
    {
        "input": "Generate a scenario-based interview question for a {job_title} position.",
        "outputs": [
            "Imagine you're joining our team and need to quickly get up to speed on a legacy codebase. How would you approach this?",
            "You discover a critical bug in production on a Friday afternoon. Walk us through your response process.",
            "A stakeholder requests a feature that you believe is technically problematic. How would you handle this situation?",
            "You're asked to estimate a complex project but have limited information. How do you approach this?",
            "Describe how you would onboard a new team member to a project you've been leading.",
            "Your team is facing a tight deadline but code quality is suffering. How do you handle this trade-off?",
            "You disagree with a technical decision made by a senior colleague. What do you do?",
            "A production system you're responsible for experiences an outage. Walk me through your incident response.",
            "You're tasked with migrating a monolith to microservices. How would you plan this transition?",
            "A key team member leaves in the middle of a critical project. How do you adapt?",
            "You notice a security vulnerability in code written by a peer. How do you handle it?",
            "Management wants to reduce infrastructure costs by 30%. What's your approach?",
            "You're asked to integrate a third-party service with poor documentation. How do you proceed?",
            "A client reports intermittent issues that you can't reproduce. How do you investigate?",
            "You need to make a technology choice that will affect the team for years. What's your process?",
            "A release causes unexpected performance degradation. How do you handle the rollback decision?",
        ]
    },
    {
        "input": "Create a situational question to assess problem-solving for {job_title}.",
        "outputs": [
            "Tell me about a time when you had to learn a new technology quickly. How did you approach it?",
            "Describe a situation where a project you were working on faced unexpected challenges. How did you adapt?",
            "Give an example of when you had to make a difficult technical decision with incomplete information.",
            "Tell me about a time when you improved a process or system significantly.",
            "Describe a situation where you had to balance multiple competing priorities.",
            "Walk me through how you handled a disagreement with your team about a technical approach.",
            "Tell me about a time when you had to push back on requirements. How did you handle it?",
            "Describe a situation where you identified and fixed a performance bottleneck.",
            "Give an example of when you had to work with a difficult stakeholder.",
            "Tell me about a time when you had to deliver bad news about a project timeline.",
        ]
    },
    {
        "input": "Generate a problem-solving scenario for {job_title} {interview_stage}.",
        "outputs": [
            "Your application is experiencing slow database queries. Walk me through your debugging process.",
            "Users are reporting that the system is slow during peak hours. How would you investigate?",
            "A deployment failed and the team is unsure why. How do you approach root cause analysis?",
            "You've inherited a codebase with no tests. How do you prioritize what to test first?",
            "The system needs to handle 10x more traffic next month. What's your scaling strategy?",
            "A third-party API you depend on starts returning errors intermittently. What do you do?",
        ]
    },
    {
        "input": "Create a leadership scenario question for {job_title} role.",
        "outputs": [
            "How would you handle a situation where two team members have conflicting technical opinions?",
            "Describe how you would communicate a significant technical change to non-technical stakeholders.",
            "How would you handle underperformance in a team member?",
            "What would you do if you noticed low team morale affecting productivity?",
            "How would you balance technical debt reduction with feature development?",
            "Describe your approach to running effective technical meetings.",
        ]
    },
]

BEHAVIORAL_QUESTION_TEMPLATES = [
    {
        "input": "Generate a behavioral interview question for {job_title} candidate.",
        "outputs": [
            "Tell me about a time when you had to collaborate with a difficult team member.",
            "Describe a situation where you received critical feedback. How did you respond?",
            "Give an example of when you went above and beyond in your role.",
            "Tell me about a failure you experienced. What did you learn from it?",
            "Describe a time when you had to persuade others to adopt your idea.",
            "Tell me about a project you're particularly proud of and why.",
            "Describe a situation where you had to work under pressure to meet a deadline.",
            "Give an example of how you handled conflicting priorities from different stakeholders.",
            "Tell me about a time when you had to quickly adapt to a change in requirements.",
            "Describe a situation where you identified an opportunity for improvement without being asked.",
            "Tell me about a time when you mentored or helped develop a colleague.",
            "Give an example of when you had to say no to a request. How did you handle it?",
            "Describe a time when you had to work with limited resources or constraints.",
            "Tell me about a situation where your initial approach didn't work. What did you do?",
            "Give an example of how you've contributed to a positive team culture.",
        ]
    },
    {
        "input": "Create a STAR method question for {job_title} interview.",
        "outputs": [
            "Describe a specific situation where you had to meet a challenging deadline. What was the task, what actions did you take, and what was the result?",
            "Tell me about a time when you disagreed with a decision. What was the situation, and how did you handle it?",
            "Give me an example of when you identified a problem before others noticed it. What did you do?",
            "Describe a situation where you had to learn something new to complete a project successfully.",
            "Tell me about a time when you received feedback that changed your approach to work.",
        ]
    },
    {
        "input": "Generate a culture fit question for {job_title} at a startup.",
        "outputs": [
            "How do you handle ambiguity and changing priorities?",
            "Describe your ideal work environment and team dynamics.",
            "How do you approach work-life balance, especially during crunch periods?",
            "What motivates you to do your best work?",
            "How do you stay productive when working with minimal supervision?",
            "What role do you typically take in a team setting?",
        ]
    },
]

# Expanded HR FAQ templates
HR_FAQ_TEMPLATES = [
    {"input": "What is the interview process like?", "output": "Our interview process typically consists of: 1) HR Screening Call (20-30 min), 2) Technical Interview (60 min), 3) Team Culture Fit (45 min), and 4) Final Round with Hiring Manager. The entire process usually takes 2-4 weeks."},
    {"input": "How long does the hiring process take?", "output": "The typical hiring process takes 2-4 weeks from initial application to offer. This includes resume screening, interviews, and final decision-making."},
    {"input": "What should I expect in the technical interview?", "output": "The technical interview includes coding exercises, system design discussions (for senior roles), questions about past projects, and problem-solving scenarios. We recommend reviewing fundamentals and practicing coding."},
    {"input": "Is remote work available?", "output": "We offer flexible work arrangements including fully remote, hybrid, and in-office options depending on the role and team requirements. Your recruiter can provide specific details for your position."},
    {"input": "What benefits does the company offer?", "output": "We offer comprehensive benefits including health/dental/vision insurance, 401(k) with company match, flexible PTO, parental leave, professional development budget, and wellness programs."},
    {"input": "How should I prepare for my interview?", "output": "To prepare: 1) Research our company and products, 2) Review the job description, 3) Prepare examples using the STAR method, 4) Practice technical skills if applicable, 5) Prepare thoughtful questions."},
    {"input": "What happens after my interview?", "output": "After your interview, the hiring team reviews all feedback within 2-3 business days. Your recruiter will contact you about next steps, whether that's another round or an offer discussion."},
    {"input": "What is the company culture like?", "output": "We foster a collaborative, inclusive, and innovative culture. We value transparency, continuous learning, and work-life balance. Teams are empowered to make decisions."},
    {"input": "Do you sponsor work visas?", "output": "Yes, we sponsor H-1B and other work visas for qualified candidates. Please indicate your visa requirements when applying so we can discuss options."},
    {"input": "What is the salary range for this position?", "output": "Salary ranges are competitive and based on experience, location, and role level. Your recruiter will share specific ranges during the initial screening call."},
    {"input": "Is relocation assistance available?", "output": "We offer relocation assistance for certain roles and levels. This typically includes moving expenses and temporary housing. Details vary by position."},
    {"input": "What opportunities for growth are available?", "output": "We offer clear career paths, internal mobility programs, mentorship opportunities, learning budgets, and regular promotion cycles. We believe in growing talent from within."},
    {"input": "What is the team structure?", "output": "Teams are typically organized into cross-functional pods of 5-8 people including engineers, product managers, and designers. Teams have autonomy over their projects and technical decisions."},
    {"input": "How do you handle performance reviews?", "output": "We conduct formal reviews twice a year with continuous feedback throughout. Reviews include self-assessment, peer feedback, and manager evaluation focusing on impact and growth."},
    {"input": "What's your tech stack?", "output": "Our core tech stack includes Python, TypeScript, React, PostgreSQL, AWS, and Kubernetes. We're always evaluating new technologies and teams have flexibility in their choices."},
    {"input": "Do you offer equity compensation?", "output": "Yes, we offer competitive equity packages including stock options or RSUs depending on your level. Equity is a key part of our total compensation philosophy."},
    {"input": "What's your approach to work-life balance?", "output": "We prioritize sustainable pace and healthy work-life balance. We offer flexible hours, unlimited PTO, no-meeting days, and respect for personal time."},
    {"input": "How large is the engineering team?", "output": "Our engineering team consists of approximately 100 engineers across multiple disciplines. We're growing and looking for talented individuals to join us."},
    {"input": "What development methodologies do you use?", "output": "We practice agile development with two-week sprints, daily standups, and regular retrospectives. Teams have autonomy to adapt processes to their needs."},
    {"input": "How do you onboard new hires?", "output": "Our onboarding program includes orientation sessions, mentor pairing, structured learning paths, and a 30-60-90 day plan. We aim to get new hires productive and connected quickly."},
    {"input": "What learning opportunities do you provide?", "output": "We provide annual learning budgets, internal tech talks, conference attendance, online course subscriptions, and dedicated time for skill development."},
    {"input": "Can I meet the team before accepting?", "output": "Absolutely! We encourage candidates to meet potential teammates during the interview process or through informal coffee chats before making a decision."},
    {"input": "What's the dress code?", "output": "We have a casual dress code. Wear whatever makes you comfortable and productive. For client meetings, business casual is appreciated."},
    {"input": "Do you have an employee referral program?", "output": "Yes, we have a referral bonus program. Employees who refer successful candidates receive bonuses after the new hire's probation period."},
]


def generate_question_training_data() -> List[Dict]:
    """Generate training examples for question generation - expanded for 10k+ examples."""
    training_data = []
    
    # Get all skills as a flat list
    all_skills = []
    for domain, skills in SKILLS_BY_DOMAIN.items():
        all_skills.extend(skills)
    
    # Generate technical questions - multiple combinations
    for template in TECHNICAL_QUESTION_TEMPLATES:
        for domain, skills in SKILLS_BY_DOMAIN.items():
            for skill in skills:
                # Use all job titles for more variety
                for job_title in JOB_TITLES:
                    input_template = template["input"]
                    
                    # Handle different template variables
                    format_dict = {"skill": skill, "job_title": job_title}
                    if "{experience_level}" in input_template:
                        for exp_level in EXPERIENCE_LEVELS:
                            format_dict["experience_level"] = exp_level
                            input_text = input_template.format(**format_dict)
                            output_text = random.choice(template["outputs"]).format(skill=skill)
                            training_data.append({
                                "input": input_text,
                                "output": output_text,
                                "type": "question_generation",
                                "category": "technical"
                            })
                    elif "{interview_stage}" in input_template:
                        for stage in INTERVIEW_STAGES:
                            format_dict["interview_stage"] = stage
                            input_text = input_template.format(**format_dict)
                            output_text = random.choice(template["outputs"]).format(skill=skill)
                            training_data.append({
                                "input": input_text,
                                "output": output_text,
                                "type": "question_generation",
                                "category": "technical"
                            })
                    else:
                        input_text = input_template.format(**format_dict)
                        # Generate multiple outputs for same input to increase diversity
                        for output in random.sample(template["outputs"], min(3, len(template["outputs"]))):
                            output_text = output.format(skill=skill)
                            training_data.append({
                                "input": input_text,
                                "output": output_text,
                                "type": "question_generation",
                                "category": "technical"
                            })
    
    # Generate scenario questions - more combinations
    for template in SCENARIO_QUESTION_TEMPLATES:
        for job_title in JOB_TITLES:
            input_template = template["input"]
            
            if "{interview_stage}" in input_template:
                for stage in INTERVIEW_STAGES:
                    input_text = input_template.format(job_title=job_title, interview_stage=stage)
                    for output in random.sample(template["outputs"], min(3, len(template["outputs"]))):
                        training_data.append({
                            "input": input_text,
                            "output": output,
                            "type": "question_generation",
                            "category": "scenario"
                        })
            else:
                input_text = input_template.format(job_title=job_title)
                # Add more outputs per input
                for output in random.sample(template["outputs"], min(5, len(template["outputs"]))):
                    training_data.append({
                        "input": input_text,
                        "output": output,
                        "type": "question_generation",
                        "category": "scenario"
                    })
    
    # Generate behavioral questions - more combinations
    for template in BEHAVIORAL_QUESTION_TEMPLATES:
        for job_title in JOB_TITLES:
            input_text = template["input"].format(job_title=job_title)
            for output in random.sample(template["outputs"], min(5, len(template["outputs"]))):
                training_data.append({
                    "input": input_text,
                    "output": output,
                    "type": "question_generation",
                    "category": "behavioral"
                })
    
    return training_data


def generate_faq_training_data() -> List[Dict]:
    """Generate training examples for HR FAQ responses - expanded variations."""
    training_data = []
    
    question_variations = [
        lambda q: q,
        lambda q: q.lower(),
        lambda q: q.replace("?", ""),
        lambda q: f"Can you tell me {q.lower()}",
        lambda q: f"I want to know {q.lower().replace('?', '')}",
        lambda q: f"Please explain {q.lower().replace('?', '')}",
        lambda q: f"Could you clarify {q.lower().replace('?', '')}",
        lambda q: f"What about {q.lower().replace('?', '')}",
        lambda q: f"I'm curious about {q.lower().replace('?', '')}",
        lambda q: f"Help me understand {q.lower().replace('?', '')}",
    ]
    
    for faq in HR_FAQ_TEMPLATES:
        for variation_fn in question_variations:
            try:
                variation = variation_fn(faq["input"])
                training_data.append({
                    "input": f"Answer this HR question: {variation}",
                    "output": faq["output"],
                    "type": "hr_faq",
                    "category": "faq"
                })
            except:
                continue
    
    return training_data


def generate_skill_extraction_data() -> List[Dict]:
    """Generate training examples for skill extraction from text - expanded."""
    training_data = []
    
    # Generate more diverse skill extraction examples
    all_skills = []
    for domain, skills in SKILLS_BY_DOMAIN.items():
        all_skills.extend(skills)
    
    sentence_templates = [
        "I have {years} years of experience with {skills}",
        "Proficient in {skills}",
        "Expert in {skills} with hands-on experience",
        "Strong background in {skills}",
        "Experienced with {skills} in production environments",
        "Skilled in {skills} and related technologies",
        "Knowledge of {skills} gained through multiple projects",
        "Familiar with {skills} from my previous roles",
        "Certified in {skills}",
        "Led projects using {skills}",
        "Built scalable systems with {skills}",
        "Developed applications using {skills}",
        "Implemented solutions leveraging {skills}",
        "Worked extensively with {skills}",
        "Deep expertise in {skills}",
    ]
    
    for _ in range(500):  # Generate 500 skill extraction examples
        num_skills = random.randint(2, 5)
        selected_skills = random.sample(all_skills, num_skills)
        skills_str = ", ".join(selected_skills)
        
        template = random.choice(sentence_templates)
        years = random.randint(1, 15)
        
        sentence = template.format(skills=skills_str, years=years)
        
        training_data.append({
            "input": f"Extract skills from: {sentence}",
            "output": skills_str,
            "type": "skill_extraction",
            "category": "extraction"
        })
    
    return training_data


def generate_fit_analysis_data() -> List[Dict]:
    """Generate training examples for candidate fit analysis - expanded."""
    training_data = []
    
    all_skills = []
    for domain, skills in SKILLS_BY_DOMAIN.items():
        all_skills.extend(skills)
    
    fit_templates = [
        {
            "pattern": "good_match",
            "outputs": [
                "Good Fit: Strong match on core requirements ({matched}). Recommend proceeding to interview.",
                "Strong Match: Candidate meets key requirements ({matched}). Highly recommend for next round.",
                "Excellent Fit: Experience aligns well with role requirements ({matched}). Priority candidate.",
            ]
        },
        {
            "pattern": "partial_match",
            "outputs": [
                "Partial Fit: Matches some requirements ({matched}) but missing ({missing}). Consider if willing to train.",
                "Moderate Match: Has relevant skills ({matched}) but gaps in ({missing}). Interview with caution.",
                "Mixed Fit: Strong in ({matched}) but lacks ({missing}). May need additional evaluation.",
            ]
        },
        {
            "pattern": "no_match",
            "outputs": [
                "Poor Fit: Candidate skills don't align with role requirements. Not recommended.",
                "No Match: Significant gap between candidate experience and job requirements.",
                "Mismatch: Background in different domain. Consider for other openings instead.",
            ]
        },
    ]
    
    for _ in range(300):  # Generate 300 fit analysis examples
        job = random.choice(JOB_TITLES)
        
        # Randomly select required and candidate skills
        required_skills = random.sample(all_skills, random.randint(3, 6))
        
        # Determine match level
        match_level = random.choice(["good_match", "partial_match", "no_match"])
        
        if match_level == "good_match":
            candidate_skills = required_skills.copy()
            if random.random() > 0.5:
                candidate_skills.append(random.choice(all_skills))
            matched = ", ".join(required_skills[:3])
            output = random.choice(fit_templates[0]["outputs"]).format(matched=matched)
        elif match_level == "partial_match":
            num_match = len(required_skills) // 2
            candidate_skills = required_skills[:num_match] + random.sample(all_skills, 2)
            matched = ", ".join(required_skills[:num_match])
            missing = ", ".join(required_skills[num_match:])
            output = random.choice(fit_templates[1]["outputs"]).format(matched=matched, missing=missing)
        else:
            candidate_skills = random.sample(all_skills, 4)
            while any(s in required_skills for s in candidate_skills):
                candidate_skills = random.sample(all_skills, 4)
            output = random.choice(fit_templates[2]["outputs"])
        
        input_text = f"Analyze fit: Candidate has {', '.join(candidate_skills)} for {job} role requiring {', '.join(required_skills)}"
        
        training_data.append({
            "input": input_text,
            "output": output,
            "type": "fit_analysis",
            "category": "analysis"
        })
    
    return training_data


def generate_answer_generation_data() -> List[Dict]:
    """Generate training examples for generating helpful interview answers."""
    training_data = []
    
    answer_templates = [
        {
            "input": "Help me answer: Tell me about yourself for a {job_title} role.",
            "outputs": [
                "Focus on your relevant experience, key achievements, and why you're interested in this role. Start with your current position, highlight 2-3 major accomplishments, and connect your background to the job requirements.",
                "Structure your answer: 1) Current role and key responsibilities, 2) Previous relevant experience, 3) Why this opportunity excites you. Keep it to 2-3 minutes.",
                "Highlight your professional journey, emphasizing experiences most relevant to the {job_title} position. End with what motivates you about this opportunity.",
            ]
        },
        {
            "input": "How should I answer 'What is your greatest weakness?' for {job_title}?",
            "outputs": [
                "Choose a genuine weakness that isn't critical to the role, explain what you're doing to improve, and share progress you've made. Be authentic but strategic.",
                "Pick a real area for growth, describe specific steps you're taking to address it, and mention any improvements you've seen. Avoid clichés like 'perfectionism'.",
                "Be honest about a skill you're developing, show self-awareness, and demonstrate commitment to improvement with concrete examples.",
            ]
        },
        {
            "input": "What's a good answer to 'Why do you want to work here?' for {job_title}?",
            "outputs": [
                "Research the company's mission, recent projects, and culture. Connect specific aspects to your career goals and values. Show genuine enthusiasm.",
                "Mention specific things that attract you: company mission, tech stack, growth opportunities, or team culture. Be specific and authentic.",
                "Combine company research with personal career goals. Explain how this role aligns with your aspirations and what unique value you can bring.",
            ]
        },
    ]
    
    for template in answer_templates:
        for job_title in JOB_TITLES:
            input_text = template["input"].format(job_title=job_title)
            for output in template["outputs"]:
                output_text = output.format(job_title=job_title)
                training_data.append({
                    "input": input_text,
                    "output": output_text,
                    "type": "answer_help",
                    "category": "coaching"
                })
    
    return training_data


def main():
    """Generate all training data and save to files."""
    output_dir = Path("backend/data")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("Generating training data...")
    
    # Generate all training data
    question_data = generate_question_training_data()
    print(f"  Question generation: {len(question_data)} examples")
    
    faq_data = generate_faq_training_data()
    print(f"  FAQ responses: {len(faq_data)} examples")
    
    skill_data = generate_skill_extraction_data()
    print(f"  Skill extraction: {len(skill_data)} examples")
    
    fit_data = generate_fit_analysis_data()
    print(f"  Fit analysis: {len(fit_data)} examples")
    
    answer_data = generate_answer_generation_data()
    print(f"  Answer coaching: {len(answer_data)} examples")
    
    # Combine all data
    all_data = question_data + faq_data + skill_data + fit_data + answer_data
    random.shuffle(all_data)
    
    # Limit to target size (15k examples) for manageable training time
    target_size = 15000
    if len(all_data) > target_size:
        print(f"\nLimiting dataset from {len(all_data)} to {target_size} examples for manageable training time")
        all_data = all_data[:target_size]
    
    print(f"\nTotal examples: {len(all_data)}")
    
    # Split into train/val (90/10)
    split_idx = int(len(all_data) * 0.9)
    train_data = all_data[:split_idx]
    val_data = all_data[split_idx:]
    
    # Save training data
    train_file = output_dir / "question_gen_train.jsonl"
    with open(train_file, "w") as f:
        for item in train_data:
            f.write(json.dumps(item) + "\n")
    
    # Save validation data
    val_file = output_dir / "question_gen_val.jsonl"
    with open(val_file, "w") as f:
        for item in val_data:
            f.write(json.dumps(item) + "\n")
    
    print(f"\nGenerated {len(train_data)} training examples")
    print(f"Generated {len(val_data)} validation examples")
    print(f"Saved to {train_file} and {val_file}")
    
    # Print category breakdown
    categories = {}
    for item in all_data:
        cat = item["type"]
        categories[cat] = categories.get(cat, 0) + 1
    
    print("\nCategory breakdown:")
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count}")


if __name__ == "__main__":
    main()
