Software Requirements Specifications
for
A Synthetic Image Dataset Generation System 🙂
Version 1.0

Prepared by:
Colton Zachary,
Ren Kang Lee, 
Beaux Dolf,
Aden Holton

Table of Contents
                                                                                	
Revision History                                                                                                          	
1.Introduction                                                                                                        
 1.1     	Purpose and Scope	
 1.2     	Definitions, Acronyms and Abbreviations  	
 1.3     	References	
 1.4     	Overview

2. Overall Description
 2.1 Product Perspective
 2.2 Product Functions
 2.3 User Classes and Characteristics
 2.4 Constraints
 2.5 Assumptions and Dependencies

3. Specific Requirements
 3.1 External Interface Requirements
  3.1.1 User Interfaces
  3.1.2 Hardware Interfaces
  3.1.3 Software Interfaces
  3.1.4 Communications Interfaces

 3.2 Functional Requirements
  3.2.1 Event Management
  3.2.2 Group A Image Generation
  3.2.3 Group B Image Generation
  3.2.4 Group C Image Generation
  3.2.5 Dataset Management
  3.2.6 Dataset Validation

 3.3 Performance Requirements

 3.4 Software System Attributes
  3.4.1 Reliability
  3.4.2 Availability
  3.4.3 Maintainability
  3.4.4 Usability

 3.5 Design Constraints




// gotta add more as we go	






















Revision History
Name
Date
Reason For Changes
Version
Ren Kang Lee
9/23/2026
Section 1, 2.2, 3.1.1, 3.2 - Initialization.
1.0
Colton Zachary
9/23/2026
Section 2 - Initialization
1.0
Beaux Dolf
9/23/2026
Section 3.1-3.3 - Initialization
1.0
Aden Holton
9/23/2026
Section 3.4, 3.5 - Initialization
1.0

1.             Introduction
1.1           Purpose and Scope
The purpose of this document is to provide a detailed description of the Synthetic Image Dataset Generation System. It describes the system's purpose, scope, functionality, constraints, interfaces, and interactions with external AI services. It is intended to give the client and development team a shared understanding of the proposed solution, and it will serve as a reference throughout the development, testing, and deployment phases. It is also presented for client approval as the foundation for the first version of the system.
The Synthetic Image Dataset Generation System is a modular software system for creating and managing controlled synthetic image datasets. The system generates images that represent events by combining event information, contextual information, and generative AI models. Users select an event, choose a generation approach, and the system produces images for that event. It then stores each image with its associated data and metadata, and makes the resulting dataset available for browsing and validation.
The system will support three approaches to image generation. Basic event-based generation (Group A) produces images directly from event information. Context-aware generation (Group B) adds contextual information to improve accuracy and relevance. Feedback-based generation (Group C) uses feedback from the user or an AI model to refine generated images.
The system will consist of separate components for event management, prompt generation, AI model access, image generation and storage, and dataset validation and browsing. It will interact with at least one approved external image-generation AI model, and with external AI services for prompt generation and image analysis. The system will include error handling, testing, and version control.
The first version of the system will focus on the complete workflow from event selection to a validated, browsable dataset. Out of scope for this version are the creation of original event data by the system, the training of AI models, and the generation of images outside the restrictions and safeguards of the approved AI models.
1.2           Definitions, Acronyms and Abbreviations
Term
Definition
User
A dataset user familiar with AI models and image generation who loads and selects events, provides feedback, and browses the generated dataset 
Developer
A member of the development team who configures AI models and maintains the system 
Admin/Administrator
A system administrator with permission to configure, manage, and troubleshoot the system 
SRS
Software Requirements Specification
AI
Artificial Intelligence 
LLM
Large Language Model; an AI model that processes and generates text, used here for prompt generation
API
Application Programming Interface; the means by which the system communicates with external AI services
Event
A described occurrence, including its details, that serves as the subject of image generation
Contextual Information
Additional information about an event's setting or circumstances used to improve generated images
Prompt
Text instructions given to an image-generation model describing the image to produce
Metadata
Data describing a generated image, such as its source event, generation approach, prompt, and creation time
Synthetic Dataset
A collection of AI-generated images and their associated data and metadata
Group A / B / C 
Basic event-based, context-aware, and feedback-based generation, respectively
Hugging face
Free API to access agents



1.3           References
IEEE Std 830-1998, IEEE Recommended Practice for Software Requirements Specifications. IEEE, 1998. 
1.4           Overview
The rest of this document is organized as follows. Section 2 gives an overall description of the system, including its product perspective, main functions, user classes, constraints, and assumptions and dependencies. Section 3 details the specific requirements: external interface requirements, functional requirements for event management, each of the three image-generation approaches, dataset management, and dataset validation, followed by performance requirements, software system attributes, and design constraints. 

2. Overall  Description
2.1 Product Perspective
The Synthetic Image Dataset Generation system is a software system designed to create and manage controlled synthetic image datasets. The system accomplishes this by using event information, contextual information, and generative AI models to generate images representing events. The system will consist of separate components for event management, prompt generation, AI model access, image generation and storage, and dataset validation and browsing. The system will interact with external AI services when generating images and obtaining feedback.
2.2 Product Functions
The system will allow users to select and view event information for image generation. It will support multiple approaches to image generation, including basic event-based generation, context-aware generation, and feedback-based generation. The system will store images and their associated data and metadata, and allow users to view and browse the dataset resulting from these generated images. 
2.3 User Classes and Characteristics
The primary user of the system will be a dataset user familiar with the concept of AI models and image generation, who will be able to load and select events for image generation, provide feedback to the generative models, and browse the images and data resulting from these actions. Developers and system administrators will also interact with the system to configure the AI models and troubleshoot any errors that may occur.
2.4 Constraints
The system must be implemented as a modular software system divided into clear components. The system will use a minimum of one approved image-generation AI model that will abide by the rules and constraints associated with any external AI service or API. The project must include testing, version control, and error handling. Generated images should abide by the restrictions and safeguards of the AI model and be appropriate for all ages.
2.5 Assumptions and Dependencies
The system assumes that users will provide valid event information containing all information required for the AI model to generate an image accurate to the user’s needs. The system also is dependent on the functionality of the external AI model for image generation, prompt generation, and image analysis. The system will also be dependent on any database software used for data organization and handling the resulting images.
3. Specific Requirements
3.1 External Interface Requirements
3.1.1 User Interface
The system will provide a graphical user interface that will allow the user to load, view, and select any event information for image generation. The interface will provide the ability to generally navigate the program and, more specifically, generate and manage the image generation process. The user will also be able to view previously generated images, along with their associated metadata, as well as filter the dataset of images. The user interface will clearly demonstrate what action the system is taking as well as display appropriate status and error messages
3.1.2 Hardware Interfaces
The system will not require any nonstandard hardware peripherals. In order to use the system, the user must have a computer capable of running the application and accessing the internet. Any additional hardware requirements will be dependent on the requirements associated with the external AI tools selected for implementation.
3.1.3 Software Interfaces
The system will interact extensively with external software interfaces, primarily being the external AI models used for image generation. The system must support at least one image-generation model, and may include additional AI models for other purposes such as prompt generation and image analysis. The system will interact with the software used to store any data and metadata relating to the stored event information and images.
3.1.4 Communication Interfaces
The system will require network communication in order to communicate with the external AI models used for image generation. The system must be able to send information to any external AI services and receive data like generated images or prompts. The system should be able to track and handle any communication errors and identify them if they are to occur, and clearly display and document the issue to the user.
3.2 Functional Requirements
3.2.1 Event Management
The Event Management function will allow users to load, view, and select events that will be used for synthetic image generation. Each event will contain the information necessary for the system to generate an image, including an event ID, event description, location, date, and approximate time.
Inputs
The system will accept event records containing an event ID, event description, location, date, and approximate time.
Processing
The system will load the provided event records and make valid events available for viewing and selection. The system will verify that the required event information is present before allowing an event to be used for image generation.
Outputs
The system will display the available events to the user and allow the user to select an event for image generation. Invalid or incomplete event records will produce an appropriate error message.
3.2.2 Group A: Basic Image Generation
The Group A function will generate a synthetic image using only the basic information associated with a selected event. Group A will provide the simplest image-generation process and will not use additional contextual information.
Inputs
The system will use the selected event's event description, location, date, and approximate time as inputs for Group A image generation.
Processing
The system will create a prompt using the basic event information and submit the prompt to the configured image-generation model. The system will receive the generated image and store the image and its associated information.
Outputs
The system will produce a generated image and save the prompt used to create the image. The generated image will be associated with the event ID and identified as a Group A image.
3.2.3 Group B: Context-Aware Image Generation
The Group B function will generate a synthetic image using the basic event information along with additional verified contextual information. Context may include information such as weather, season, landmarks, local environment, or lighting.
Inputs
The system will use the selected event's basic information and additional verified contextual information.
Processing
The system will provide the event and contextual information to an LLM to assist in creating a detailed image-generation prompt. The resulting prompt will be provided to the configured image-generation model to generate the synthetic image.
Outputs
The system will produce a generated Group B image and save the prompt used to create the image. The generated image will be associated with the appropriate event ID and identified as a Group B image.
3.2.4 Group C: Feedback-Based Image Generation
Introduction
The Group C image generation process will use the event information and verified contextual information from Group B. After an image is generated, a multimodal AI model will analyze the image for potential mismatches with the event information and context. The system will use the feedback to revise the image prompt and generate an improved image. The system will perform one feedback and revision cycle.
Inputs
Event description
Event location
Event date
Approximate event time
Verified contextual information
Initial generated image
Initial image generation prompt
Processing
The system will first generate an image using the Group B process. The generated image will then be provided to a multimodal AI model for analysis. The model will compare the image against the event information and verified contextual information and provide feedback about potential mismatches. The system will use this feedback to revise the image generation prompt and submit the revised prompt to the image-generation model. The resulting image will be stored as the improved ‘Group C’ image.
Outputs
Initial generated image
Feedback from the multimodal AI model
Revised image generation prompt
Improved generated image
Associated event ID
Group C identification
Stored prompt and image metadata
3.2.5 Dataset Management
Introduction
The system will store generated images and their associated information in a consistent structure. Users will be able to browse and filter the generated dataset based on available event and image information.
Inputs
Generated images
Event IDs
Image generation prompts
Group identification
Image file names
Associated event information and metadata
Processing
The system will associate each generated image with its corresponding event and store the required metadata. The system will organize the generated images and metadata consistently so that they can be retrieved and viewed. Users will be able to browse and filter the stored dataset.
Outputs
Stored generated images
Stored image metadata
Dataset records associated with event IDs
Filtered or browsed dataset results
3.2.6 Dataset Validation
Introduction
The system will validate the generated dataset to ensure that required images and metadata are present and correctly associated with their corresponding events. The system will also normalize generated images to a common format.
Inputs
Generated image files
Image metadata
Event IDs
Dataset records
Processing
The system will check that required image and metadata files exist and that each image and its metadata are correctly associated with an event ID. The system will also check that generated images meet the required common image format.
Outputs
Validation results
Identification of missing or incorrectly linked files
Normalized image files
Validation errors when dataset requirements are not met


3.3 Performance Requirements
The system's performance will depend largely on the response times of the external AI services it uses. The system should submit a request to an external AI service within 2 seconds of the user starting image generation. A Group A or Group B image should normally be generated within 60 seconds. A Group C image, which needs an extra analysis and revision cycle, should normally be generated within 3 minutes. The user interface should stay responsive while generation is in progress and show the current status of each request. Browsing and filtering a dataset of up to 1,000 images should return results within 3 seconds. Dataset validation should finish within 1 minute for a dataset of up to 1,000 images.

3.4 Software System Attributes
This section describes the quality attributes of the system: reliability, availability, maintainability, and usability.

3.4.1 Reliability
The system will handle failures from external AI services without crashing or losing data. If a request to an external AI service fails or times out, the system will retry it up to three times before reporting an error to the user. A failed generation request will not affect images or metadata that are already stored. All errors will be logged with a timestamp, the component where the error occurred, and a description, so that developers and administrators can troubleshoot them.

3.4.2 Availability
The system will be available whenever the user's computer can run the application and reach the internet. Image generation depends on the external AI services, so it will be unavailable whenever those services are unavailable. When an external service can't be reached, the system will say so to the user, and dataset browsing, filtering, and validation will still work on images already stored.

3.4.3 Maintainability
The system will be built as separate components for event management, prompt generation, AI model access, image generation and storage, and dataset validation and browsing. A component can then be changed or replaced without affecting the others. AI model settings, such as the chosen model and API endpoint, will be kept in configuration files rather than hard coded, so that models can be changed without modifying the source code. All source code will be kept under version control, and each component will have tests to confirm it still works after changes.

3.4.4 Usability
The system is intended for users who are familiar with AI models and image generation. The interface will label each action clearly and show the status of ongoing operations, such as event loading, image generation, and dataset validation. Error messages will describe the problem and, where possible, how to fix it. A user should be able to load an event, generate an image with any of the three approaches, and browse the results without needing a manual.

3.5 Design Constraints
The system must be modular and divided into clearly separated components. It must use at least one approved image-generation AI model and follow the terms of use, rate limits, and content restrictions of every external AI service or API it uses. Generated images must stay within the safeguards of the AI models and be appropriate for all ages. API keys and other credentials for external services must not be stored in the source code or in version control. All generated images must be normalized to a common image format, such as PNG, before they are stored in the dataset. The project must include testing, version control, and error handling.

Appendix A: Issues List
The following issues remain open and will be resolved as the project progresses.
Confirm the performance targets in Section 3.3 after the selected AI services have been tested.
Determine the sources that will provide the verified contextual information used in Groups B and C.
Define the common image format and resolution used for normalization.

