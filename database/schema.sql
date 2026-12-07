--
-- PostgreSQL database dump
--


-- Dumped from database version 16.15
-- Dumped by pg_dump version 16.15

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: analysis_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.analysis_results (
    result_id integer NOT NULL,
    document_id integer NOT NULL,
    result_type character varying(20) NOT NULL,
    summary text,
    similarity_score double precision,
    generated_date timestamp with time zone DEFAULT now() NOT NULL,
    summary_length character varying(10),
    key_points jsonb,
    key_info jsonb,
    parties jsonb,
    keywords jsonb,
    stats jsonb,
    comparison_id integer,
    analysis_version character varying(40),
    model_version character varying(60),
    employment_terms jsonb,
    legal_summary jsonb
);


--
-- Name: analysis_results_result_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.analysis_results_result_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: analysis_results_result_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.analysis_results_result_id_seq OWNED BY public.analysis_results.result_id;


--
-- Name: clauses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.clauses (
    clause_id integer NOT NULL,
    document_id integer NOT NULL,
    clause_type character varying(100) NOT NULL,
    content text NOT NULL,
    location character varying(255),
    confidence_score double precision,
    start_char integer,
    end_char integer,
    label_scheme character varying(40) NOT NULL,
    model_version character varying(60),
    probabilities jsonb,
    needs_review boolean DEFAULT false NOT NULL,
    extracted jsonb,
    CONSTRAINT ck_clauses_nine_labels CHECK ((((label_scheme)::text <> 'bd-employment-9class-v1'::text) OR ((clause_type)::text = ANY ((ARRAY['Employment Terms'::character varying, 'Salary & Compensation'::character varying, 'Working Hours'::character varying, 'Leave & Holidays'::character varying, 'Probation'::character varying, 'Termination'::character varying, 'Notice Period'::character varying, 'Responsibilities'::character varying, 'Confidentiality'::character varying])::text[]))))
);


--
-- Name: clauses_clause_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.clauses_clause_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: clauses_clause_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.clauses_clause_id_seq OWNED BY public.clauses.clause_id;


--
-- Name: comparisons; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.comparisons (
    comparison_id integer NOT NULL,
    user_id integer NOT NULL,
    document_a_id integer NOT NULL,
    document_b_id integer NOT NULL,
    similarity_score double precision NOT NULL,
    result_json jsonb NOT NULL,
    created_date timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_comparisons_distinct_docs CHECK ((document_a_id <> document_b_id))
);


--
-- Name: comparisons_comparison_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.comparisons_comparison_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: comparisons_comparison_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.comparisons_comparison_id_seq OWNED BY public.comparisons.comparison_id;


--
-- Name: compliance_findings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.compliance_findings (
    finding_id integer NOT NULL,
    result_id integer NOT NULL,
    document_id integer NOT NULL,
    clause_id integer,
    finding_type character varying(30) NOT NULL,
    severity character varying(10) NOT NULL,
    topic character varying(100),
    title character varying(255) NOT NULL,
    message text NOT NULL,
    evidence jsonb,
    provision_key character varying(60),
    certainty character varying(10) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_findings_certainty CHECK (((certainty)::text = ANY ((ARRAY['low'::character varying, 'medium'::character varying])::text[]))),
    CONSTRAINT ck_findings_severity CHECK (((severity)::text = ANY ((ARRAY['review'::character varying, 'info'::character varying])::text[]))),
    CONSTRAINT ck_findings_type CHECK (((finding_type)::text = ANY ((ARRAY['potential_inconsistency'::character varying, 'differs_from_reference'::character varying, 'could_not_verify'::character varying, 'missing_information'::character varying, 'conflicting_sources'::character varying])::text[])))
);


--
-- Name: compliance_findings_finding_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.compliance_findings_finding_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: compliance_findings_finding_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.compliance_findings_finding_id_seq OWNED BY public.compliance_findings.finding_id;


--
-- Name: document_texts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.document_texts (
    text_id integer NOT NULL,
    document_id integer NOT NULL,
    raw_text text NOT NULL,
    cleaned_text text NOT NULL,
    page_count integer,
    word_count integer,
    sentence_count integer,
    extracted_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: document_texts_text_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.document_texts_text_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: document_texts_text_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.document_texts_text_id_seq OWNED BY public.document_texts.text_id;


--
-- Name: documents; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.documents (
    document_id integer NOT NULL,
    user_id integer NOT NULL,
    title character varying(255) NOT NULL,
    file_path character varying(500) NOT NULL,
    file_type character varying(10) NOT NULL,
    original_filename character varying(255),
    file_size integer,
    upload_date timestamp with time zone DEFAULT now() NOT NULL,
    processing_status character varying(20) NOT NULL,
    error_message text,
    document_category character varying(40),
    category_method character varying(10),
    source_metadata jsonb,
    CONSTRAINT ck_documents_category CHECK (((document_category IS NULL) OR ((document_category)::text = ANY ((ARRAY['appointment_letter'::character varying, 'employment_agreement'::character varying, 'probation_agreement'::character varying, 'termination_letter'::character varying, 'resignation_letter'::character varying, 'salary_compensation_policy'::character varying, 'leave_working_hour_policy'::character varying, 'other'::character varying])::text[])))),
    CONSTRAINT ck_documents_category_method CHECK (((category_method IS NULL) OR ((category_method)::text = ANY ((ARRAY['user'::character varying, 'rule'::character varying, 'none'::character varying])::text[])))),
    CONSTRAINT ck_documents_file_type CHECK (((file_type)::text = ANY ((ARRAY['pdf'::character varying, 'docx'::character varying])::text[]))),
    CONSTRAINT ck_documents_status CHECK (((processing_status)::text = ANY ((ARRAY['uploaded'::character varying, 'processing'::character varying, 'processed'::character varying, 'analyzing'::character varying, 'analyzed'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: documents_document_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.documents_document_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: documents_document_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.documents_document_id_seq OWNED BY public.documents.document_id;


--
-- Name: legal_references; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.legal_references (
    reference_id integer NOT NULL,
    result_id integer NOT NULL,
    document_id integer NOT NULL,
    clause_id integer,
    clause_label character varying(100),
    clause_start integer,
    clause_end integer,
    provision_key character varying(60) NOT NULL,
    legal_document character varying(255) NOT NULL,
    section character varying(60),
    heading character varying(255),
    source_url character varying(500),
    text_status character varying(40),
    verification_required boolean NOT NULL,
    corpus_version character varying(80) NOT NULL,
    relevance_score double precision NOT NULL,
    relevance_reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: legal_references_reference_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.legal_references_reference_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: legal_references_reference_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.legal_references_reference_id_seq OWNED BY public.legal_references.reference_id;


--
-- Name: revoked_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.revoked_tokens (
    jti character varying(64) NOT NULL,
    user_id integer NOT NULL,
    revoked_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: search_history; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.search_history (
    search_id integer NOT NULL,
    user_id integer NOT NULL,
    query_text character varying(500) NOT NULL,
    result_count integer NOT NULL,
    top_document_id integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: search_history_search_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.search_history_search_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: search_history_search_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.search_history_search_id_seq OWNED BY public.search_history.search_id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    user_id integer NOT NULL,
    name character varying(100) NOT NULL,
    email character varying(100) NOT NULL,
    password_hash character varying(255) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.users_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: users_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.users_user_id_seq OWNED BY public.users.user_id;


--
-- Name: analysis_results result_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.analysis_results ALTER COLUMN result_id SET DEFAULT nextval('public.analysis_results_result_id_seq'::regclass);


--
-- Name: clauses clause_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.clauses ALTER COLUMN clause_id SET DEFAULT nextval('public.clauses_clause_id_seq'::regclass);


--
-- Name: comparisons comparison_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.comparisons ALTER COLUMN comparison_id SET DEFAULT nextval('public.comparisons_comparison_id_seq'::regclass);


--
-- Name: compliance_findings finding_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.compliance_findings ALTER COLUMN finding_id SET DEFAULT nextval('public.compliance_findings_finding_id_seq'::regclass);


--
-- Name: document_texts text_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_texts ALTER COLUMN text_id SET DEFAULT nextval('public.document_texts_text_id_seq'::regclass);


--
-- Name: documents document_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents ALTER COLUMN document_id SET DEFAULT nextval('public.documents_document_id_seq'::regclass);


--
-- Name: legal_references reference_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.legal_references ALTER COLUMN reference_id SET DEFAULT nextval('public.legal_references_reference_id_seq'::regclass);


--
-- Name: search_history search_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.search_history ALTER COLUMN search_id SET DEFAULT nextval('public.search_history_search_id_seq'::regclass);


--
-- Name: users user_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users ALTER COLUMN user_id SET DEFAULT nextval('public.users_user_id_seq'::regclass);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: analysis_results analysis_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.analysis_results
    ADD CONSTRAINT analysis_results_pkey PRIMARY KEY (result_id);


--
-- Name: clauses clauses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.clauses
    ADD CONSTRAINT clauses_pkey PRIMARY KEY (clause_id);


--
-- Name: comparisons comparisons_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.comparisons
    ADD CONSTRAINT comparisons_pkey PRIMARY KEY (comparison_id);


--
-- Name: compliance_findings compliance_findings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.compliance_findings
    ADD CONSTRAINT compliance_findings_pkey PRIMARY KEY (finding_id);


--
-- Name: document_texts document_texts_document_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_texts
    ADD CONSTRAINT document_texts_document_id_key UNIQUE (document_id);


--
-- Name: document_texts document_texts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_texts
    ADD CONSTRAINT document_texts_pkey PRIMARY KEY (text_id);


--
-- Name: documents documents_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (document_id);


--
-- Name: legal_references legal_references_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.legal_references
    ADD CONSTRAINT legal_references_pkey PRIMARY KEY (reference_id);


--
-- Name: revoked_tokens revoked_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.revoked_tokens
    ADD CONSTRAINT revoked_tokens_pkey PRIMARY KEY (jti);


--
-- Name: search_history search_history_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.search_history
    ADD CONSTRAINT search_history_pkey PRIMARY KEY (search_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: ix_analysis_results_document_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_analysis_results_document_id ON public.analysis_results USING btree (document_id);


--
-- Name: ix_clauses_document_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_clauses_document_id ON public.clauses USING btree (document_id);


--
-- Name: ix_comparisons_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_comparisons_user_id ON public.comparisons USING btree (user_id);


--
-- Name: ix_compliance_findings_document_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_compliance_findings_document_id ON public.compliance_findings USING btree (document_id);


--
-- Name: ix_compliance_findings_result_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_compliance_findings_result_id ON public.compliance_findings USING btree (result_id);


--
-- Name: ix_documents_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_documents_user_id ON public.documents USING btree (user_id);


--
-- Name: ix_legal_references_document_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_legal_references_document_id ON public.legal_references USING btree (document_id);


--
-- Name: ix_legal_references_result_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_legal_references_result_id ON public.legal_references USING btree (result_id);


--
-- Name: ix_search_history_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_search_history_user_id ON public.search_history USING btree (user_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: analysis_results analysis_results_comparison_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.analysis_results
    ADD CONSTRAINT analysis_results_comparison_id_fkey FOREIGN KEY (comparison_id) REFERENCES public.comparisons(comparison_id) ON DELETE SET NULL;


--
-- Name: analysis_results analysis_results_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.analysis_results
    ADD CONSTRAINT analysis_results_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: clauses clauses_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.clauses
    ADD CONSTRAINT clauses_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: comparisons comparisons_document_a_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.comparisons
    ADD CONSTRAINT comparisons_document_a_id_fkey FOREIGN KEY (document_a_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: comparisons comparisons_document_b_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.comparisons
    ADD CONSTRAINT comparisons_document_b_id_fkey FOREIGN KEY (document_b_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: comparisons comparisons_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.comparisons
    ADD CONSTRAINT comparisons_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: compliance_findings compliance_findings_clause_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.compliance_findings
    ADD CONSTRAINT compliance_findings_clause_id_fkey FOREIGN KEY (clause_id) REFERENCES public.clauses(clause_id) ON DELETE SET NULL;


--
-- Name: compliance_findings compliance_findings_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.compliance_findings
    ADD CONSTRAINT compliance_findings_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: compliance_findings compliance_findings_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.compliance_findings
    ADD CONSTRAINT compliance_findings_result_id_fkey FOREIGN KEY (result_id) REFERENCES public.analysis_results(result_id) ON DELETE CASCADE;


--
-- Name: document_texts document_texts_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.document_texts
    ADD CONSTRAINT document_texts_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: documents documents_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: legal_references legal_references_clause_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.legal_references
    ADD CONSTRAINT legal_references_clause_id_fkey FOREIGN KEY (clause_id) REFERENCES public.clauses(clause_id) ON DELETE SET NULL;


--
-- Name: legal_references legal_references_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.legal_references
    ADD CONSTRAINT legal_references_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(document_id) ON DELETE CASCADE;


--
-- Name: legal_references legal_references_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.legal_references
    ADD CONSTRAINT legal_references_result_id_fkey FOREIGN KEY (result_id) REFERENCES public.analysis_results(result_id) ON DELETE CASCADE;


--
-- Name: revoked_tokens revoked_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.revoked_tokens
    ADD CONSTRAINT revoked_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: search_history search_history_top_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.search_history
    ADD CONSTRAINT search_history_top_document_id_fkey FOREIGN KEY (top_document_id) REFERENCES public.documents(document_id) ON DELETE SET NULL;


--
-- Name: search_history search_history_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.search_history
    ADD CONSTRAINT search_history_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--


