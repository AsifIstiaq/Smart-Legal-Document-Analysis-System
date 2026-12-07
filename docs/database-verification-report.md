# Database verification report

> **Historical record (previous 5-class contract release).** Labels such as "Payment" below come from the old model and are kept as legacy rows (`label_scheme = contract-5class-v1`). For the current release see `testing-report.md` and `database-design.md` (migration `a7d4e2b91c10`).


Captured from the real PostgreSQL 16 instance used in the build sandbox, **after** `verify_live setup`, a **full stop/start of the PostgreSQL service and a new Flask process**, and `verify_live after-restart` (all checks passed; see `testing-report.md`). Row contents are the verification user's data, not fabricated.

```
$ \dt
              List of relations
 Schema |       Name       | Type  |  Owner   
--------+------------------+-------+----------
 public | alembic_version  | table | postgres
 public | analysis_results | table | postgres
 public | clauses          | table | postgres
 public | comparisons      | table | postgres
 public | document_texts   | table | postgres
 public | documents        | table | postgres
 public | revoked_tokens   | table | postgres
 public | search_history   | table | postgres
 public | users            | table | postgres
(9 rows)


$ \d users
                                           Table "public.users"
    Column     |           Type           | Collation | Nullable |                Default                 
---------------+--------------------------+-----------+----------+----------------------------------------
 user_id       | integer                  |           | not null | nextval('users_user_id_seq'::regclass)
 name          | character varying(100)   |           | not null | 
 email         | character varying(100)   |           | not null | 
 password_hash | character varying(255)   |           | not null | 
 created_at    | timestamp with time zone |           | not null | now()
 updated_at    | timestamp with time zone |           | not null | now()
Indexes:
    "users_pkey" PRIMARY KEY, btree (user_id)
    "ix_users_email" UNIQUE, btree (email)
Referenced by:
    TABLE "comparisons" CONSTRAINT "comparisons_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    TABLE "documents" CONSTRAINT "documents_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    TABLE "revoked_tokens" CONSTRAINT "revoked_tokens_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    TABLE "search_history" CONSTRAINT "search_history_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE


$ \d documents
                                               Table "public.documents"
      Column       |           Type           | Collation | Nullable |                    Default                     
-------------------+--------------------------+-----------+----------+------------------------------------------------
 document_id       | integer                  |           | not null | nextval('documents_document_id_seq'::regclass)
 user_id           | integer                  |           | not null | 
 title             | character varying(255)   |           | not null | 
 file_path         | character varying(500)   |           | not null | 
 file_type         | character varying(10)    |           | not null | 
 original_filename | character varying(255)   |           |          | 
 file_size         | integer                  |           |          | 
 upload_date       | timestamp with time zone |           | not null | now()
 processing_status | character varying(20)    |           | not null | 
 error_message     | text                     |           |          | 
Indexes:
    "documents_pkey" PRIMARY KEY, btree (document_id)
    "ix_documents_user_id" btree (user_id)
Check constraints:
    "ck_documents_file_type" CHECK (file_type::text = ANY (ARRAY['pdf'::character varying, 'docx'::character varying]::text[]))
    "ck_documents_status" CHECK (processing_status::text = ANY (ARRAY['uploaded'::character varying, 'processing'::character varying, 'processed'::character varying, 'analyzing'::character varying, 'analyzed'::character varying, 'failed'::character varying]::text[]))
Foreign-key constraints:
    "documents_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
Referenced by:
    TABLE "analysis_results" CONSTRAINT "analysis_results_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
    TABLE "clauses" CONSTRAINT "clauses_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
    TABLE "comparisons" CONSTRAINT "comparisons_document_a_id_fkey" FOREIGN KEY (document_a_id) REFERENCES documents(document_id) ON DELETE CASCADE
    TABLE "comparisons" CONSTRAINT "comparisons_document_b_id_fkey" FOREIGN KEY (document_b_id) REFERENCES documents(document_id) ON DELETE CASCADE
    TABLE "document_texts" CONSTRAINT "document_texts_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
    TABLE "search_history" CONSTRAINT "search_history_top_document_id_fkey" FOREIGN KEY (top_document_id) REFERENCES documents(document_id) ON DELETE SET NULL


$ Foreign keys and delete rules
   child_table    |               conname               |                                      definition                                      
------------------+-------------------------------------+--------------------------------------------------------------------------------------
 documents        | documents_user_id_fkey              | FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
 revoked_tokens   | revoked_tokens_user_id_fkey         | FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
 clauses          | clauses_document_id_fkey            | FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
 comparisons      | comparisons_document_a_id_fkey      | FOREIGN KEY (document_a_id) REFERENCES documents(document_id) ON DELETE CASCADE
 comparisons      | comparisons_document_b_id_fkey      | FOREIGN KEY (document_b_id) REFERENCES documents(document_id) ON DELETE CASCADE
 comparisons      | comparisons_user_id_fkey            | FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
 document_texts   | document_texts_document_id_fkey     | FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
 search_history   | search_history_top_document_id_fkey | FOREIGN KEY (top_document_id) REFERENCES documents(document_id) ON DELETE SET NULL
 search_history   | search_history_user_id_fkey         | FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
 analysis_results | analysis_results_comparison_id_fkey | FOREIGN KEY (comparison_id) REFERENCES comparisons(comparison_id) ON DELETE SET NULL
 analysis_results | analysis_results_document_id_fkey   | FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
(11 rows)


$ Unique / check constraints
           tbl            |                    conname                     |                                                                                                                  pg_get_constraintdef                                                                                                                   
--------------------------+------------------------------------------------+---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 -                        | cardinal_number_domain_check                   | CHECK ((VALUE >= 0))
 -                        | yes_or_no_check                                | CHECK (((VALUE)::text = ANY ((ARRAY['YES'::character varying, 'NO'::character varying])::text[])))
 pg_default_acl           | pg_default_acl_role_nsp_obj_index              | UNIQUE (defaclrole, defaclnamespace, defaclobjtype)
 pg_tablespace            | pg_tablespace_spcname_index                    | UNIQUE (spcname)
 pg_type                  | pg_type_typname_nsp_index                      | UNIQUE (typname, typnamespace)
 pg_attribute             | pg_attribute_relid_attnam_index                | UNIQUE (attrelid, attname)
 pg_proc                  | pg_proc_proname_args_nsp_index                 | UNIQUE (proname, proargtypes, pronamespace)
 pg_class                 | pg_class_relname_nsp_index                     | UNIQUE (relname, relnamespace)
 pg_authid                | pg_authid_rolname_index                        | UNIQUE (rolname)
 pg_auth_members          | pg_auth_members_member_role_index              | UNIQUE (member, roleid, grantor)
 pg_auth_members          | pg_auth_members_role_member_index              | UNIQUE (roleid, member, grantor)
 pg_database              | pg_database_datname_index                      | UNIQUE (datname)
 pg_foreign_server        | pg_foreign_server_name_index                   | UNIQUE (srvname)
 pg_user_mapping          | pg_user_mapping_user_server_index              | UNIQUE (umuser, umserver)
 pg_foreign_data_wrapper  | pg_foreign_data_wrapper_name_index             | UNIQUE (fdwname)
 pg_am                    | pg_am_name_index                               | UNIQUE (amname)
 pg_amop                  | pg_amop_fam_strat_index                        | UNIQUE (amopfamily, amoplefttype, amoprighttype, amopstrategy)
 pg_amop                  | pg_amop_opr_fam_index                          | UNIQUE (amopopr, amoppurpose, amopfamily)
 pg_amproc                | pg_amproc_fam_proc_index                       | UNIQUE (amprocfamily, amproclefttype, amprocrighttype, amprocnum)
 pg_attrdef               | pg_attrdef_adrelid_adnum_index                 | UNIQUE (adrelid, adnum)
 pg_cast                  | pg_cast_source_target_index                    | UNIQUE (castsource, casttarget)
 pg_constraint            | pg_constraint_conrelid_contypid_conname_index  | UNIQUE (conrelid, contypid, conname)
 pg_conversion            | pg_conversion_default_index                    | UNIQUE (connamespace, conforencoding, contoencoding, oid)
 pg_conversion            | pg_conversion_name_nsp_index                   | UNIQUE (conname, connamespace)
 pg_language              | pg_language_name_index                         | UNIQUE (lanname)
 pg_namespace             | pg_namespace_nspname_index                     | UNIQUE (nspname)
 pg_opclass               | pg_opclass_am_name_nsp_index                   | UNIQUE (opcmethod, opcname, opcnamespace)
 pg_operator              | pg_operator_oprname_l_r_n_index                | UNIQUE (oprname, oprleft, oprright, oprnamespace)
 pg_rewrite               | pg_rewrite_rel_rulename_index                  | UNIQUE (ev_class, rulename)
 pg_trigger               | pg_trigger_tgrelid_tgname_index                | UNIQUE (tgrelid, tgname)
 pg_opfamily              | pg_opfamily_am_name_nsp_index                  | UNIQUE (opfmethod, opfname, opfnamespace)
 pg_extension             | pg_extension_name_index                        | UNIQUE (extname)
 pg_policy                | pg_policy_polrelid_polname_index               | UNIQUE (polrelid, polname)
 pg_statistic_ext         | pg_statistic_ext_name_index                    | UNIQUE (stxname, stxnamespace)
 pg_collation             | pg_collation_name_enc_nsp_index                | UNIQUE (collname, collencoding, collnamespace)
 pg_event_trigger         | pg_event_trigger_evtname_index                 | UNIQUE (evtname)
 pg_enum                  | pg_enum_typid_label_index                      | UNIQUE (enumtypid, enumlabel)
 pg_enum                  | pg_enum_typid_sortorder_index                  | UNIQUE (enumtypid, enumsortorder)
 pg_range                 | pg_range_rngmultitypid_index                   | UNIQUE (rngmultitypid)
 pg_transform             | pg_transform_type_lang_index                   | UNIQUE (trftype, trflang)
 pg_ts_dict               | pg_ts_dict_dictname_index                      | UNIQUE (dictname, dictnamespace)
 pg_ts_parser             | pg_ts_parser_prsname_index                     | UNIQUE (prsname, prsnamespace)
 pg_ts_config             | pg_ts_config_cfgname_index                     | UNIQUE (cfgname, cfgnamespace)
 pg_ts_template           | pg_ts_template_tmplname_index                  | UNIQUE (tmplname, tmplnamespace)
 pg_replication_origin    | pg_replication_origin_roname_index             | UNIQUE (roname)
 pg_subscription          | pg_subscription_subname_index                  | UNIQUE (subdbid, subname)
 pg_publication           | pg_publication_pubname_index                   | UNIQUE (pubname)
 pg_publication_rel       | pg_publication_rel_prrelid_prpubid_index       | UNIQUE (prrelid, prpubid)
 pg_publication_namespace | pg_publication_namespace_pnnspid_pnpubid_index | UNIQUE (pnnspid, pnpubid)
 pg_parameter_acl         | pg_parameter_acl_parname_index                 | UNIQUE (parname)
 documents                | ck_documents_file_type                         | CHECK (((file_type)::text = ANY ((ARRAY['pdf'::character varying, 'docx'::character varying])::text[])))
 documents                | ck_documents_status                            | CHECK (((processing_status)::text = ANY ((ARRAY['uploaded'::character varying, 'processing'::character varying, 'processed'::character varying, 'analyzing'::character varying, 'analyzed'::character varying, 'failed'::character varying])::text[])))
 comparisons              | ck_comparisons_distinct_docs                   | CHECK ((document_a_id <> document_b_id))
 document_texts           | document_texts_document_id_key                 | UNIQUE (document_id)
(54 rows)


$ select user_id,name,email,left(password_hash,14)||... as hash_prefix,created_at from users;
 user_id |    name     |          email          |    hash_prefix    |          created_at           
---------+-------------+-------------------------+-------------------+-------------------------------
       1 | Verify User | verify.user@example.com | scrypt:32768:8... | 2026-10-12 19:07:27.905049+00
(1 row)


$ documents
 document_id | user_id |       title        | file_type |                file_path                | processing_status 
-------------+---------+--------------------+-----------+-----------------------------------------+-------------------
           1 |       1 | lease agreement v1 | docx      | 1/6c8bb7bdc26f422f86f2e3c4bf04c833.docx | analyzed
           2 |       1 | lease agreement v2 | docx      | 1/d90af15c46134c86bb3c45ea93bdb54a.docx | analyzed
           3 |       1 | service agreement  | pdf       | 1/11d3a8273dab4d62a2bcc5717b675df2.pdf  | analyzed
(3 rows)


$ clauses (first 8)
 clause_id | document_id |         clause_type         | conf |                 location                 |                         content                         
-----------+-------------+-----------------------------+------+------------------------------------------+---------------------------------------------------------
         1 |           1 | Termination                 | 0.76 | 1. TERM · Paragraph 2                    | 1.1 The lease shall begin on February 1, 2025 and conti
         2 |           1 | Payment                     | 0.96 | 2. RENT AND PAYMENT · Paragraph 3        | 2.1 The Tenant shall pay monthly rent of $1,200 to the 
         3 |           1 | Payment                     | 0.79 | 2. RENT AND PAYMENT · Paragraph 4        | 2.2 Payment must be completed within 30 days of the inv
         4 |           1 | Payment                     | 0.97 | 2. RENT AND PAYMENT · Paragraph 5        | 2.3 Late payments shall accrue interest at the rate of 
         5 |           1 | Payment                     | 0.92 | 2. RENT AND PAYMENT · Paragraph 6        | 2.4 The Tenant shall pay a refundable security deposit 
         6 |           1 | Responsibility / Obligation | 0.93 | 3. TENANT RESPONSIBILITIES · Paragraph 7 | 3.1 The Tenant shall keep the apartment clean and in go
         7 |           1 | Responsibility / Obligation | 0.82 | 3. TENANT RESPONSIBILITIES · Paragraph 8 | 3.2 The Tenant shall not sublet the apartment or keep p
         8 |           1 | Responsibility / Obligation | 0.95 | 3. TENANT RESPONSIBILITIES · Paragraph 9 | 3.3 The Tenant is responsible for any damage caused by 
(8 rows)


$ clauses per type
         clause_type         | count 
-----------------------------+-------
 Payment                     |     9
 Responsibility / Obligation |     9
 Termination                 |     9
 Confidentiality             |     3
(4 rows)


$ analysis_results
 result_id | document_id | result_type | similarity_score | summary_length |                           summary                            
-----------+-------------+-------------+------------------+----------------+--------------------------------------------------------------
         1 |           1 | analysis    |                  | medium         | 2.1 The Tenant shall pay monthly rent of $1,200 to the Landl
         2 |           2 | analysis    |                  | medium         | 2.1 The Tenant shall pay monthly rent of $1,350 to the Landl
         3 |           3 | analysis    |                  | medium         | The Service Provider shall develop and deliver a web-based i
         4 |           1 | comparison  |            95.37 |                | Compared with 'lease agreement v2': 95.4% similar; 3 modifie
(4 rows)


$ row counts
        t         | count 
------------------+-------
 users            |     1
 documents        |     3
 document_texts   |     3
 clauses          |    30
 analysis_results |     4
 comparisons      |     1
 search_history   |     1
(7 rows)

```
